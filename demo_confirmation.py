"""
Demo script for Part 18 — User Confirmation Manager.
Demonstrates confirmation lifecycle, fingerprinting, user binding, expiration timeouts,
multilingual approval parsing, and integration with PlanSafetyGate.
IMPORTANT: THIS DEMO DOES NOT EXECUTE ANY OS ACTIONS OR OS APIS.
"""

from assistant.assistant_intent import AssistantIntent, RiskLevel
from authentication.user import User
from authentication.user_role import UserRole
from confirmation.confirmation_manager import ConfirmationManager
from confirmation.confirmation_state import ConfirmationState
from planner.task_plan import TaskPlan
from planner.task_step import TaskStep


def run_demo():
    print("==================================================")
    print("JARVIS USER CONFIRMATION MANAGER DEMO (PART 18)")
    print("==================================================\n")

    simulated_clock = 1000.0
    conf_mgr = ConfirmationManager(timeout_seconds=30.0, time_provider=lambda: simulated_clock)

    owner = User(user_id="user_001", display_name="Project Owner", role=UserRole.OWNER)
    user_b = User(user_id="user_002", display_name="Stranger User", role=UserRole.AUTHORIZED_USER)

    # DEMO 1: Open Chrome (No confirmation required)
    print("--- DEMO 1: Open Chrome (Safe Action — No Confirmation Required) ---")
    p1 = TaskPlan(plan_id="p1", original_request="open chrome", status="READY")
    p1.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.OPEN_APPLICATION.value, target="Chrome", risk_level=RiskLevel.LOW_RISK.value))
    req1, res1 = conf_mgr.request_confirmation(p1, owner)
    print(f"Confirmation Required: {res1.requires_confirmation} | State: {res1.state} | Reason: {res1.reason}\n")

    # DEMO 2: Download file (User says "Yes" -> APPROVED)
    print("--- DEMO 2: Download File (Explicit Approval 'Yes') ---")
    p2 = TaskPlan(plan_id="p2", original_request="download report.pdf", status="READY")
    p2.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="report.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req2, res2 = conf_mgr.request_confirmation(p2, owner)
    print(f"Request Created:      ID={req2.confirmation_id} | State={req2.state}")
    print(f"Summary:              '{req2.summary}'")

    res2_app = conf_mgr.process_user_response("yes please", owner.user_id, p2)
    print(f"User Response:        'yes please'")
    print(f"Approval Result:      Success={res2_app.success} | State={res2_app.state} | Reason={res2_app.reason}\n")

    # DEMO 3: Download file (User says "No" -> REJECTED)
    print("--- DEMO 3: Download File (Explicit Rejection 'No') ---")
    p3 = TaskPlan(plan_id="p3", original_request="download file.pdf", status="READY")
    p3.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="file.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req3, _ = conf_mgr.request_confirmation(p3, owner)

    res3_rej = conf_mgr.process_user_response("no cancel it", owner.user_id, p3)
    print(f"User Response:        'no cancel it'")
    print(f"Rejection Result:     Success={res3_rej.success} | State={res3_rej.state} | Reason={res3_rej.reason}\n")

    # DEMO 4: Download file (User says "Maybe" -> AMBIGUOUS / PENDING)
    print("--- DEMO 4: Download File (Ambiguous Response 'Maybe') ---")
    p4 = TaskPlan(plan_id="p4", original_request="download file.pdf", status="READY")
    p4.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="file.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req4, _ = conf_mgr.request_confirmation(p4, owner)

    res4_amb = conf_mgr.process_user_response("maybe later", owner.user_id, p4)
    print(f"User Response:        'maybe later'")
    print(f"Ambiguous Result:     Success={res4_amb.success} | State={res4_amb.state} | Reason={res4_amb.reason}\n")

    # DEMO 5: Expired confirmation timeout
    print("--- DEMO 5: Timeout Expiration ---")
    p5 = TaskPlan(plan_id="p5", original_request="move file.pdf to documents", status="READY")
    p5.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.MOVE_FILE.value, target="file.pdf", parameters={"destination": "Documents"}, risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req5, _ = conf_mgr.request_confirmation(p5, owner)

    # Advance clock past 30s timeout
    simulated_clock = 1035.0
    res5_exp = conf_mgr.approve_confirmation(req5.confirmation_id, owner.user_id, p5)
    print(f"Approval after 35s:   Success={res5_exp.success} | State={res5_exp.state} | Reason={res5_exp.reason}\n")

    # Reset clock
    simulated_clock = 2000.0

    # DEMO 6: Wrong user attempts approval
    print("--- DEMO 6: User Binding Protection (Wrong User Approval Attempt) ---")
    p6 = TaskPlan(plan_id="p6", original_request="download data.zip", status="READY")
    p6.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="data.zip", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req6, _ = conf_mgr.request_confirmation(p6, owner)

    res6_wrong = conf_mgr.approve_confirmation(req6.confirmation_id, user_b.user_id, p6)
    print(f"User B Attempt:       Success={res6_wrong.success} | State={res6_wrong.state} | Reason={res6_wrong.reason}\n")

    # DEMO 7: Plan modified after approval request
    print("--- DEMO 7: Plan Fingerprint Protection (Plan Modification Detected) ---")
    p7 = TaskPlan(plan_id="p7", original_request="download safe.txt", status="READY")
    p7.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="safe.txt", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
    req7, _ = conf_mgr.request_confirmation(p7, owner)

    # Modify plan target before approval
    p7_modified = TaskPlan(plan_id="p7", original_request="download safe.txt", status="READY")
    p7_modified.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="hacked.exe", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))

    res7_mod = conf_mgr.approve_confirmation(req7.confirmation_id, owner.user_id, p7_modified)
    print(f"Modified Plan Attempt: Success={res7_mod.success} | State={res7_mod.state} | Reason={res7_mod.reason}\n")

    # DEMO 8: High-risk System Shutdown
    print("--- DEMO 8: High-Risk Action (System Shutdown Confirmation) ---")
    p8 = TaskPlan(plan_id="p8", original_request="shutdown computer", status="READY")
    p8.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.SYSTEM_SHUTDOWN.value, risk_level=RiskLevel.HIGH_RISK.value))
    req8, _ = conf_mgr.request_confirmation(p8, owner)
    print(f"Confirmation Request: ID={req8.confirmation_id} | Summary='{req8.summary}'")

    res8_app = conf_mgr.process_user_response("yes proceed", owner.user_id, p8)
    print(f"User Approved:        Success={res8_app.success} | State={res8_app.state} | Reason={res8_app.reason}\n")

    # DEMO 9: Multilingual confirmation
    print("--- DEMO 9: Multilingual Approval Parsing ---")
    multi_phrases = [
        ("English", "yes"),
        ("Telugu", "అవును"),
        ("Hindi", "हाँ"),
        ("Kannada", "ಹೌದು"),
        ("Tamil", "ஆம்"),
    ]
    for lang, phrase in multi_phrases:
        p_lang = TaskPlan(plan_id=f"p_{lang}", original_request=f"download file for {lang}", status="READY")
        p_lang.add_step(TaskStep(step_id="s1", order=1, intent=AssistantIntent.DOWNLOAD.value, target="file.pdf", risk_level=RiskLevel.CONFIRMATION_REQUIRED.value))
        req_l, _ = conf_mgr.request_confirmation(p_lang, owner)
        res_l = conf_mgr.process_user_response(phrase, owner.user_id, p_lang)
        phrase_repr = phrase.encode('unicode_escape').decode('ascii') if lang != "English" else phrase
        print(f"[{lang}] Phrase: '{phrase_repr}' -> Parsed State: {res_l.state} (Success={res_l.success})")



    print("\n==================================================")
    print("DEMO COMPLETED — NO OS ACTIONS EXECUTED")
    print("==================================================")


if __name__ == "__main__":
    run_demo()
