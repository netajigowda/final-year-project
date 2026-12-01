"""
BrowserController Implementation for Part 21 — JARVIS Controlled Browser Automation.
Provides controlled abstraction for browser launch, search, URL navigation, tab management,
and session state control using Playwright.
STRICT SECURITY ENFORCEMENT — NO SUBPROCESS, OS.SYSTEM, EVAL, EXEC, COOKIE EXTRACTION, OR UNRESTRICTED JS.
"""

import logging
import time
import urllib.parse
from typing import Any, Callable, Dict, List, Optional, Tuple, Union
from browser.browser_definition import BrowserDefinition
from browser.browser_registry import BrowserRegistry
from browser.browser_result import BrowserResult
from utils.config_loader import load_config

logger = logging.getLogger("MultimodalControl")

# Forbidden URL schemes
FORBIDDEN_URL_SCHEMES = (
    "file:",
    "javascript:",
    "data:",
    "vbscript:",
    "about:",
    "chrome:",
    "edge:",
)


def validate_and_normalize_url(url_input: str) -> Tuple[bool, Optional[str], Optional[str]]:
    """
    Validates and normalizes user-provided URL string.

    Returns:
        Tuple[bool, Optional[str], Optional[str]]: (is_valid, normalized_url, error_message)
    """
    if not url_input or not isinstance(url_input, str) or not url_input.strip():
        return False, None, "URL parameter is missing or empty."

    raw_url = url_input.strip()
    lower_url = raw_url.lower()

    # Check forbidden schemes
    for forbidden in FORBIDDEN_URL_SCHEMES:
        if lower_url.startswith(forbidden):
            return False, None, f"FORBIDDEN_URL_SCHEME: Scheme '{forbidden}' is not permitted for security."

    # Parse scheme
    parsed = urllib.parse.urlparse(raw_url)
    scheme = parsed.scheme.lower() if parsed.scheme else ""

    if scheme:
        if scheme not in ("http", "https"):
            return False, None, f"UNSUPPORTED_URL_SCHEME: Only 'http' and 'https' schemes are supported. Received '{scheme}'."
        normalized = raw_url
    else:
        # Prepend https:// if no scheme provided
        normalized = f"https://{raw_url}"
        parsed = urllib.parse.urlparse(normalized)

    if not parsed.netloc:
        return False, None, f"INVALID_URL: Could not parse host domain from '{raw_url}'."

    return True, normalized, None


class BrowserController:
    """
    Controlled browser execution engine operating exclusively on approved BrowserDefinitions.
    Tracks browser session state and performs safe navigation operations via Playwright.
    """

    def __init__(
        self,
        registry: Optional[BrowserRegistry] = None,
        config: Optional[Dict[str, Any]] = None,
        playwright_instance: Optional[Any] = None,
    ) -> None:
        """
        Initialize BrowserController.
        """
        self.registry: BrowserRegistry = registry or BrowserRegistry()

        if config is None:
            full_config = load_config()
            config = full_config.get("browser", {})

        self.enabled: bool = bool(config.get("enabled", True))
        self.real_actions_enabled: bool = bool(config.get("real_actions_enabled", False))
        self.headless: bool = bool(config.get("headless", False))
        self.default_browser: str = str(config.get("default_browser", "Chrome"))
        self.search_engine_url: str = str(config.get("search_engine_url", "https://www.google.com/search?q="))

        # Session State
        self.active_browser_name: Optional[str] = None
        self.active_url: Optional[str] = None
        self.active_definition: Optional[BrowserDefinition] = None

        # Playwright handle references (used when real_actions_enabled=True)
        self._pw_instance: Optional[Any] = playwright_instance
        self._pw_browser: Optional[Any] = None
        self._pw_context: Optional[Any] = None
        self._pw_page: Optional[Any] = None

        # Simulated Session State (used when real_actions_enabled=False or mocked)
        self._simulated_history: List[str] = []
        self._simulated_history_idx: int = -1
        self._simulated_tabs: List[str] = []
        self._simulated_active_tab_idx: int = -1

        logger.info(
            f"BrowserController initialized | enabled={self.enabled}, "
            f"real_actions_enabled={self.real_actions_enabled}, headless={self.headless}, "
            f"default_browser='{self.default_browser}'"
        )

    def is_session_active(self) -> bool:
        """
        Checks whether an active browser session exists.
        """
        if not self.enabled or not self.active_browser_name:
            return False
        if self.real_actions_enabled:
            return self._pw_page is not None and not getattr(self._pw_page, "is_closed", lambda: True)()
        return self._simulated_active_tab_idx >= 0 and len(self._simulated_tabs) > 0

    def open_browser(
        self,
        name_or_def: Optional[Union[str, BrowserDefinition]] = None,
        url: Optional[str] = None,
        time_provider: Optional[Any] = None,
    ) -> BrowserResult:
        """
        Opens an approved desktop web browser and starts a controlled browser session.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.enabled:
            return BrowserResult(
                success=False,
                action="OPEN",
                message="BrowserController module is disabled in configuration.",
                executed=False,
                timestamp=now,
            )

        target_name = name_or_def or self.default_browser
        if isinstance(target_name, BrowserDefinition):
            b_def = target_name
        else:
            b_def = self.registry.resolve(str(target_name))

        if b_def is None:
            target_str = target_name.name if isinstance(target_name, BrowserDefinition) else str(target_name)
            logger.warning(f"BrowserControl OPEN blocked: '{target_str}' is not in the approved allowlist.")
            return BrowserResult(
                success=False,
                action="OPEN",
                browser_name=target_str,
                message=f"Browser '{target_str}' is not in the approved allowlist.",
                executed=False,
                error="UNAPPROVED_BROWSER",
                timestamp=now,
            )

        if not b_def.enabled:
            logger.warning(f"BrowserControl OPEN blocked: '{b_def.name}' is disabled.")
            return BrowserResult(
                success=False,
                action="OPEN",
                browser_name=b_def.name,
                message=f"Browser '{b_def.name}' is disabled in configuration.",
                executed=False,
                error="BROWSER_DISABLED",
                timestamp=now,
            )

        # Initial target URL or blank
        start_url = "about:blank"
        if url:
            valid, norm_url, err_msg = validate_and_normalize_url(url)
            if not valid:
                return BrowserResult(
                    success=False,
                    action="OPEN",
                    browser_name=b_def.name,
                    message=err_msg or "Invalid URL",
                    executed=False,
                    error="INVALID_URL",
                    timestamp=now,
                )
            start_url = norm_url

        if not self.real_actions_enabled:
            # Simulated Open
            self.active_browser_name = b_def.name
            self.active_definition = b_def
            self.active_url = start_url
            self._simulated_tabs = [start_url]
            self._simulated_active_tab_idx = 0
            self._simulated_history = [start_url]
            self._simulated_history_idx = 0

            logger.info(f"BrowserControl OPEN simulated (dry-run): '{b_def.name}' at '{start_url}'")
            return BrowserResult(
                success=True,
                action="OPEN",
                browser_name=b_def.name,
                url=start_url,
                message=f"Successfully opened browser '{b_def.name}' (simulated).",
                executed=True,
                timestamp=now,
            )

        # Real Playwright Open
        try:
            success, msg = self._launch_playwright_session(b_def, start_url)
            if success:
                self.active_browser_name = b_def.name
                self.active_definition = b_def
                self.active_url = start_url
                logger.info(f"BrowserControl OPEN executed real session for '{b_def.name}'")
                return BrowserResult(
                    success=True,
                    action="OPEN",
                    browser_name=b_def.name,
                    url=start_url,
                    message=f"Successfully opened browser '{b_def.name}'.",
                    executed=True,
                    timestamp=now,
                )
            else:
                return BrowserResult(
                    success=False,
                    action="OPEN",
                    browser_name=b_def.name,
                    message=f"Failed to launch browser '{b_def.name}': {msg}",
                    executed=False,
                    error="PLAYWRIGHT_LAUNCH_FAILED",
                    timestamp=now,
                )
        except Exception as e:
            logger.error(f"BrowserControl OPEN exception launching '{b_def.name}': {e}")
            return BrowserResult(
                success=False,
                action="OPEN",
                browser_name=b_def.name,
                message=f"Exception launching browser '{b_def.name}': {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def search(
        self,
        query: str,
        browser_name: Optional[str] = None,
        time_provider: Optional[Any] = None,
    ) -> BrowserResult:
        """
        Performs a controlled search query in an active or newly launched browser session.
        """
        now = float(time_provider() if time_provider else time.time())

        if not query or not isinstance(query, str) or not query.strip():
            return BrowserResult(
                success=False,
                action="SEARCH",
                browser_name=self.active_browser_name or self.default_browser,
                message="Search query parameter is missing or empty.",
                executed=False,
                error="MISSING_QUERY",
                timestamp=now,
            )

        clean_query = query.strip()
        encoded_query = urllib.parse.quote_plus(clean_query)
        search_url = f"{self.search_engine_url}{encoded_query}"

        # Ensure browser session is active
        if not self.is_session_active():
            target_b = browser_name or self.default_browser
            open_res = self.open_browser(target_b, url=search_url, time_provider=time_provider)
            if not open_res.success:
                return BrowserResult(
                    success=False,
                    action="SEARCH",
                    browser_name=str(target_b),
                    query=clean_query,
                    message=f"Could not open browser for search: {open_res.message}",
                    executed=False,
                    error=open_res.error,
                    timestamp=now,
                )
            open_res.action = "SEARCH"
            open_res.query = clean_query
            open_res.message = f"Searched for '{clean_query}' in browser '{open_res.browser_name}'."
            return open_res

        # Active session exists -> navigate to search URL
        nav_res = self.navigate(search_url, time_provider=time_provider)
        nav_res.action = "SEARCH"
        nav_res.query = clean_query
        if nav_res.success:
            nav_res.message = f"Searched for '{clean_query}' in active browser '{self.active_browser_name}'."
        return nav_res

    def navigate(
        self,
        url: str,
        time_provider: Optional[Any] = None,
    ) -> BrowserResult:
        """
        Navigates active browser session to an approved HTTP/HTTPS URL.
        """
        now = float(time_provider() if time_provider else time.time())

        valid, norm_url, err_msg = validate_and_normalize_url(url)
        if not valid:
            return BrowserResult(
                success=False,
                action="NAVIGATE",
                browser_name=self.active_browser_name or "",
                message=err_msg or "Invalid URL",
                executed=False,
                error="INVALID_URL",
                timestamp=now,
            )

        if not self.is_session_active():
            # Open default browser with target URL
            open_res = self.open_browser(self.default_browser, url=norm_url, time_provider=time_provider)
            if not open_res.success:
                return BrowserResult(
                    success=False,
                    action="NAVIGATE",
                    browser_name=self.default_browser,
                    url=norm_url,
                    message=f"Could not open browser for navigation: {open_res.message}",
                    executed=False,
                    error=open_res.error,
                    timestamp=now,
                )
            open_res.action = "NAVIGATE"
            open_res.message = f"Navigated to '{norm_url}' in browser '{open_res.browser_name}'."
            return open_res

        # Session active
        if not self.real_actions_enabled:
            self.active_url = norm_url
            if self._simulated_active_tab_idx >= 0:
                self._simulated_tabs[self._simulated_active_tab_idx] = norm_url
            self._simulated_history.append(norm_url)
            self._simulated_history_idx = len(self._simulated_history) - 1

            logger.info(f"BrowserControl NAVIGATE simulated: '{norm_url}'")
            return BrowserResult(
                success=True,
                action="NAVIGATE",
                browser_name=self.active_browser_name or "",
                url=norm_url,
                message=f"Successfully navigated to '{norm_url}'.",
                executed=True,
                timestamp=now,
            )

        try:
            self._pw_page.goto(norm_url)
            self.active_url = norm_url
            return BrowserResult(
                success=True,
                action="NAVIGATE",
                browser_name=self.active_browser_name or "",
                url=norm_url,
                message=f"Successfully navigated to '{norm_url}'.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            logger.error(f"BrowserControl NAVIGATE error: {e}")
            return BrowserResult(
                success=False,
                action="NAVIGATE",
                browser_name=self.active_browser_name or "",
                url=norm_url,
                message=f"Navigation failed: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def back(self, time_provider: Optional[Any] = None) -> BrowserResult:
        """
        Navigates back in active browser history.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.is_session_active():
            return BrowserResult(
                success=False,
                action="BACK",
                message="No active browser session.",
                executed=False,
                error="NO_ACTIVE_SESSION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            if self._simulated_history_idx > 0:
                self._simulated_history_idx -= 1
                self.active_url = self._simulated_history[self._simulated_history_idx]
                if self._simulated_active_tab_idx >= 0:
                    self._simulated_tabs[self._simulated_active_tab_idx] = self.active_url
            return BrowserResult(
                success=True,
                action="BACK",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully navigated back.",
                executed=True,
                timestamp=now,
            )

        try:
            self._pw_page.go_back()
            self.active_url = self._pw_page.url
            return BrowserResult(
                success=True,
                action="BACK",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully navigated back.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            return BrowserResult(
                success=False,
                action="BACK",
                browser_name=self.active_browser_name or "",
                message=f"Failed to go back: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def forward(self, time_provider: Optional[Any] = None) -> BrowserResult:
        """
        Navigates forward in active browser history.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.is_session_active():
            return BrowserResult(
                success=False,
                action="FORWARD",
                message="No active browser session.",
                executed=False,
                error="NO_ACTIVE_SESSION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            if self._simulated_history_idx < len(self._simulated_history) - 1:
                self._simulated_history_idx += 1
                self.active_url = self._simulated_history[self._simulated_history_idx]
                if self._simulated_active_tab_idx >= 0:
                    self._simulated_tabs[self._simulated_active_tab_idx] = self.active_url
            return BrowserResult(
                success=True,
                action="FORWARD",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully navigated forward.",
                executed=True,
                timestamp=now,
            )

        try:
            self._pw_page.go_forward()
            self.active_url = self._pw_page.url
            return BrowserResult(
                success=True,
                action="FORWARD",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully navigated forward.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            return BrowserResult(
                success=False,
                action="FORWARD",
                browser_name=self.active_browser_name or "",
                message=f"Failed to go forward: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def refresh(self, time_provider: Optional[Any] = None) -> BrowserResult:
        """
        Reloads the current active browser page.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.is_session_active():
            return BrowserResult(
                success=False,
                action="REFRESH",
                message="No active browser session.",
                executed=False,
                error="NO_ACTIVE_SESSION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            return BrowserResult(
                success=True,
                action="REFRESH",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully refreshed page (simulated).",
                executed=True,
                timestamp=now,
            )

        try:
            self._pw_page.reload()
            return BrowserResult(
                success=True,
                action="REFRESH",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Successfully refreshed page.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            return BrowserResult(
                success=False,
                action="REFRESH",
                browser_name=self.active_browser_name or "",
                message=f"Failed to refresh page: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def new_tab(
        self,
        url: Optional[str] = None,
        time_provider: Optional[Any] = None,
    ) -> BrowserResult:
        """
        Opens a new tab in the active browser session.
        """
        now = float(time_provider() if time_provider else time.time())

        target_url = "about:blank"
        if url:
            valid, norm_url, err_msg = validate_and_normalize_url(url)
            if not valid:
                return BrowserResult(
                    success=False,
                    action="NEW_TAB",
                    browser_name=self.active_browser_name or "",
                    message=err_msg or "Invalid URL",
                    executed=False,
                    error="INVALID_URL",
                    timestamp=now,
                )
            target_url = norm_url

        if not self.is_session_active():
            # Open browser with initial tab
            return self.open_browser(self.default_browser, url=target_url, time_provider=time_provider)

        if not self.real_actions_enabled:
            self._simulated_tabs.append(target_url)
            self._simulated_active_tab_idx = len(self._simulated_tabs) - 1
            self.active_url = target_url
            return BrowserResult(
                success=True,
                action="NEW_TAB",
                browser_name=self.active_browser_name or "",
                url=target_url,
                message=f"Opened new tab at '{target_url}' (simulated).",
                executed=True,
                timestamp=now,
            )

        try:
            new_page = self._pw_context.new_page()
            new_page.goto(target_url)
            self._pw_page = new_page
            self.active_url = target_url
            return BrowserResult(
                success=True,
                action="NEW_TAB",
                browser_name=self.active_browser_name or "",
                url=target_url,
                message=f"Opened new tab at '{target_url}'.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            return BrowserResult(
                success=False,
                action="NEW_TAB",
                browser_name=self.active_browser_name or "",
                message=f"Failed to open new tab: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def close_tab(self, time_provider: Optional[Any] = None) -> BrowserResult:
        """
        Closes the active tab in the browser session.
        """
        now = float(time_provider() if time_provider else time.time())

        if not self.is_session_active():
            return BrowserResult(
                success=False,
                action="CLOSE_TAB",
                message="No active browser session.",
                executed=False,
                error="NO_ACTIVE_SESSION",
                timestamp=now,
            )

        if not self.real_actions_enabled:
            if len(self._simulated_tabs) > 0 and self._simulated_active_tab_idx >= 0:
                self._simulated_tabs.pop(self._simulated_active_tab_idx)
                if len(self._simulated_tabs) > 0:
                    self._simulated_active_tab_idx = max(0, self._simulated_active_tab_idx - 1)
                    self.active_url = self._simulated_tabs[self._simulated_active_tab_idx]
                else:
                    self._simulated_active_tab_idx = -1
                    self.active_url = None
                    self.active_browser_name = None

            return BrowserResult(
                success=True,
                action="CLOSE_TAB",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Closed active tab (simulated).",
                executed=True,
                timestamp=now,
            )

        try:
            self._pw_page.close()
            pages = self._pw_context.pages if self._pw_context else []
            if pages:
                self._pw_page = pages[-1]
                self.active_url = self._pw_page.url
            else:
                self.close_browser()

            return BrowserResult(
                success=True,
                action="CLOSE_TAB",
                browser_name=self.active_browser_name or "",
                url=self.active_url,
                message="Closed active tab.",
                executed=True,
                timestamp=now,
            )
        except Exception as e:
            return BrowserResult(
                success=False,
                action="CLOSE_TAB",
                browser_name=self.active_browser_name or "",
                message=f"Failed to close tab: {e}",
                executed=False,
                error=str(e),
                timestamp=now,
            )

    def close_browser(self, time_provider: Optional[Any] = None) -> BrowserResult:
        """
        Safely closes the active browser session.
        """
        now = float(time_provider() if time_provider else time.time())

        closed_name = self.active_browser_name or "Browser"

        if self.real_actions_enabled:
            try:
                if self._pw_context:
                    self._pw_context.close()
                if self._pw_browser:
                    self._pw_browser.close()
            except Exception as e:
                logger.warning(f"Error closing Playwright handle: {e}")

        # Reset session references
        self._pw_page = None
        self._pw_context = None
        self._pw_browser = None
        self.active_browser_name = None
        self.active_url = None
        self.active_definition = None
        self._simulated_tabs = []
        self._simulated_active_tab_idx = -1
        self._simulated_history = []
        self._simulated_history_idx = -1

        logger.info(f"BrowserControl CLOSE_BROWSER completed for '{closed_name}'")
        return BrowserResult(
            success=True,
            action="CLOSE_BROWSER",
            browser_name=closed_name,
            message=f"Successfully closed browser session for '{closed_name}'.",
            executed=True,
            timestamp=now,
        )

    def _launch_playwright_session(self, b_def: BrowserDefinition, start_url: str) -> Tuple[bool, str]:
        """
        Launches real Playwright browser session isolated in browser module.
        """
        try:
            from playwright.sync_api import sync_playwright
            pw = sync_playwright().start()
            self._pw_instance = pw

            engine_type = b_def.browser_type.lower()
            channel = b_def.metadata.get("channel")

            if engine_type == "chromium":
                browser_launcher = pw.chromium
            elif engine_type == "firefox":
                browser_launcher = pw.firefox
            elif engine_type == "webkit":
                browser_launcher = pw.webkit
            else:
                return False, f"Unsupported browser engine '{engine_type}'"

            launch_kwargs: Dict[str, Any] = {"headless": self.headless}
            if channel:
                launch_kwargs["channel"] = channel

            browser = browser_launcher.launch(**launch_kwargs)
            context = browser.new_context()
            page = context.new_page()

            if start_url and start_url != "about:blank":
                page.goto(start_url)

            self._pw_browser = browser
            self._pw_context = context
            self._pw_page = page
            return True, "Playwright session launched successfully."
        except Exception as e:
            return False, str(e)
