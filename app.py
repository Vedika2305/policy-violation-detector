# app.py
import datetime as dt
import streamlit as st
from policy_mapping import POLICY_CATEGORIES, find_violations

st.set_page_config(page_title="Policy Violation Detector", layout="wide")

# ---------- Modern CSS polish ----------
st.markdown(
    """
    <style>
      .block-container { padding-top: 1.4rem; max-width: 1200px; }
      /* Make text area + widgets feel tighter */
      textarea { border-radius: 12px !important; }
      /* Subtle divider look */
      hr { opacity: 0.15; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------- Helpers ----------
def severity_rank(s: str) -> int:
    s = (s or "").lower()
    return {"high": 0, "medium": 1, "low": 2}.get(s, 9)

def compute_triage(violations):
    if not violations:
        return {"risk": "None", "top_severity": "None", "count": 0, "recommendation": "Allow (No matches)"}

    top = sorted(violations, key=lambda v: severity_rank(v.get("severity")))[0]
    top_sev = (top.get("severity") or "").lower()
    count = len(violations)

    if top_sev == "high":
        return {"risk": "High", "top_severity": "High", "count": count, "recommendation": "Escalate or Reject"}
    if top_sev == "medium":
        return {"risk": "Medium", "top_severity": "Medium", "count": count, "recommendation": "Review → Likely Reject"}
    return {"risk": "Low", "top_severity": "Low", "count": count, "recommendation": "Review → Likely Allow"}

# ---------- Sidebar ----------
st.sidebar.markdown("## Detector Controls")

policy_name_to_id = {c["name"]: c["id"] for c in POLICY_CATEGORIES}
policy_id_to_obj = {c["id"]: c for c in POLICY_CATEGORIES}

selected_policy_names = st.sidebar.multiselect(
    "Policy categories",
    options=list(policy_name_to_id.keys()),
    default=list(policy_name_to_id.keys()),
)
selected_policy_ids = [policy_name_to_id[name] for name in selected_policy_names]

with st.sidebar.expander("Policy descriptions (selected)", expanded=False):
    if not selected_policy_ids:
        st.caption("Select at least one category.")
    else:
        for pid in selected_policy_ids:
            c = policy_id_to_obj.get(pid)
            if c:
                st.markdown(f"**{c['name'].title()}**")
                st.caption(c["description"])

# ---------- Session State ----------
if "last_text" not in st.session_state:
    st.session_state.last_text = ""
if "last_violations" not in st.session_state:
    st.session_state.last_violations = []
if "last_checked_at" not in st.session_state:
    st.session_state.last_checked_at = None

# ---------- Header ----------
st.title("Policy Violation Detector")
st.caption("Violation Detector  for policy review workflows (keyword + regex).")

# ---------- Top row: Checker + Triage cards ----------
left, right = st.columns([2.2, 1.2])  # columns layout [web:230]

with left:
    st.subheader("Policy Check")

    input_text = st.text_area(
        "Input text",
        height=220,
        placeholder="Paste ad copy, captions, descriptions, lyrics, or comments..."
    )

    run_check = st.button("Run Check", type="primary")

    if run_check:
        if not input_text.strip():
            st.warning("Please paste some text to analyze.")
        elif not selected_policy_ids:
            st.warning("Please select at least one policy category.")
        else:
            violations = find_violations(input_text, selected_policy_ids)
            st.session_state.last_text = input_text
            st.session_state.last_violations = violations
            st.session_state.last_checked_at = dt.datetime.now()

with right:
    st.subheader("Triage")

    triage = compute_triage(st.session_state.last_violations)
    checked_at = st.session_state.last_checked_at.strftime("%H:%M:%S") if st.session_state.last_checked_at else "—"

    # Modern metric cards (border=True) [web:231]
    st.metric("Risk", triage["risk"], border=True)
    st.metric("Matches", triage["count"], border=True)
    st.metric("Top severity", triage["top_severity"], border=True)
    st.metric("Recommendation", triage["recommendation"], border=True)
    st.caption(f"Last checked: {checked_at}")

st.divider()

# ---------- Tabs for clean navigation ----------
tab_results, tab_review, tab_why, tab_policies = st.tabs(
    ["Results", "Reviewer decision", "Why this detector", "Policies"]
)  # tabs [web:237]

with tab_results:
    st.subheader("Results")

    if st.session_state.last_checked_at is None:
        st.info("Run a check to populate results.")
    else:
        violations = st.session_state.last_violations

        if not violations:
            st.success("No matches found for the selected policy rules.")
            st.caption("This does not guarantee policy compliance; it only means no rules triggered.")
        else:
            pretty = []
            for v in violations:
                pretty.append({
                    "Category": str(v.get("category", "")).title(),
                    "Rule": str(v.get("rule", "")).title(),
                    "Severity": str(v.get("severity", "")).title(),
                    "Match": v.get("match", ""),
                    "Start": v.get("start", ""),
                    "End": v.get("end", ""),
                })

            st.dataframe(pretty, hide_index=True, use_container_width=True)  # hide index [web:191]

            with st.expander("Content reviewed", expanded=False):
                st.text(st.session_state.last_text)

with tab_review:
    st.subheader("Reviewer decision")
    st.caption("Simulates queue-based review: decision + priority + notes (audit-ready).")

    if st.session_state.last_checked_at is None:
        st.info("Run a check first, then record a reviewer decision.")
    else:
        # Use form so submission happens once (not on every keypress). [web:212][web:211]
        with st.form("review_form"):
            c1, c2, c3 = st.columns([1, 1, 1])

            with c1:
                decision = st.selectbox("Decision", ["Allow", "Reject", "Escalate"], index=0)
                priority = st.selectbox("Priority", ["Normal", "High", "Time-sensitive"], index=0)

            with c2:
                confidence = st.selectbox("Confidence", ["Low", "Medium", "High"], index=1)
                policy_basis = st.text_input(
                    "Policy basis (optional)",
                    placeholder="Example: Misleading / Scams → Misleading guarantees"
                )

            with c3:
                case_id = st.text_input("Case ID (optional)", placeholder="AUTO-0001 (optional)")

            notes = st.text_area(
                "Reviewer notes (required)",
                height=140,
                placeholder="Explain what triggered the policy, how it maps to guidance, and why this decision is correct..."
            )

            submitted = st.form_submit_button("Submit decision")  # [web:211]

        if submitted:
            if not notes.strip():
                st.error("Please add reviewer notes before submitting.")
            else:
                st.success("Decision saved (demo).")
                st.json({
                    "case_id": case_id or None,
                    "decision": decision,
                    "priority": priority,
                    "confidence": confidence,
                    "policy_basis": policy_basis or None,
                    "notes": notes,
                    "checked_at": st.session_state.last_checked_at.strftime("%Y-%m-%d %H:%M:%S"),
                    "violation_count": len(st.session_state.last_violations),
                })

with tab_why:
    st.subheader("Why this detector")
    st.markdown(
        """
Organisational texts should never be published without checks. Policy violations can cause real world damage, putting user's in danger, violating trust and ultimately damage brand image and reputation. 

- Align enforcement to policies: Dcisions should map to written policy categories, to ensure practical implementation.
- Improve reviewer efficiency: Highlight likely violations so reviewers can meet queue requirements.
- Support audits and training: Consistent rules + documented decisions make QA and training easier.
- Create a feedback loop: False positives/negatives become inputs to improve rules and guidelines.
"""
    )

with tab_policies:
    st.subheader("Policies (and why they matter)")
    st.markdown(
        """
- **Hate & Harassment**: protects users from targeted abuse and keeps participation safe.
- **Violence & Criminal Activity**: reduces threats, incitement, and immediate safety risks.
- **Adult & Sexual Content**: supports age-appropriateness and platform experience standards.
- **Misleading / Scams**: prevents fraud, deceptive claims, and user financial harm.

On evaluation, these expand into sub-policies (examples, edge cases, escalation rules) and are updated. This tool ensures that the policies are enforcing safety beyond just on paper. 
"""
    )
