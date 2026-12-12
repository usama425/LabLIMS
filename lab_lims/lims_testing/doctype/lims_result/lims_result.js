frappe.ui.form.on("LIMS Result", {
	refresh(frm) {
		if (frm.is_new()) return;
		const s = frm.doc.status;
		if (["Pending", "Entered", "Amended"].includes(s) && !frm.doc.entered_at) frm.add_custom_button(__("Submit Values"), () => frm.save().then(() => frm.call("submit_values").then(() => frm.reload_doc()))).addClass("btn-primary");
		if (["Entered", "Amended"].includes(s) && frm.doc.entered_at) {
			frm.add_custom_button(__("Submit Values Again"), () => frm.save().then(() => frm.call("submit_values").then(() => frm.reload_doc())), __("Actions"));
			frm.add_custom_button(__("Verify"), () =>
				frm.call("verify").then(
					() => frm.reload_doc(),
					() => null
				)
			).addClass("btn-primary");
			frm.add_custom_button(__("Verify with QC Override"), () =>
				frappe.prompt({ fieldname: "qc_override_reason", fieldtype: "Small Text", label: __("Why the results can be released despite the QC"), reqd: 1 }, (v) => frm.call("verify", v).then(() => frm.reload_doc()))
			, __("Actions"));
		}
		if (s === "Verified") frm.add_custom_button(__("Authorise"), () => frm.call("authorise").then(() => frm.reload_doc())).addClass("btn-primary");
		if (s === "Authorised") {
			frm.add_custom_button(__("Amend"), () =>
				frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason for the amendment"), reqd: 1 }, (v) => frm.call("amend", v).then(() => frm.reload_doc()))
			, __("Actions"));
		}
		if (!["Authorised", "Rejected"].includes(s)) {
			frm.add_custom_button(__("Reject and Recollect"), () =>
				frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("reject_result", v).then(() => frm.reload_doc()))
			, __("Actions"));
		}
		if (frm.doc.has_critical && !frm.doc.critical_notified_to) {
			frm.dashboard.set_headline_alert(`${lab_lims.pill("Critical", "red")} ${__("Call the requester and record it.")}`);
			frm.add_custom_button(__("Record Critical Call"), () =>
				frappe.prompt({ fieldname: "told_to", fieldtype: "Data", label: __("Told to (name and role)"), reqd: 1 }, (v) => frm.call("record_critical_call", v).then(() => frm.reload_doc()))
			).addClass("btn-danger");
		}
		frm.add_custom_button(__("Bench"), () => frappe.set_route("lims-bench"), __("View"));
		frm.add_custom_button(__("Order"), () => frappe.set_route("Form", "LIMS Order", frm.doc.order), __("View"));
		frm.set_df_property("values", "read_only", ["Pending", "Entered", "Amended"].includes(s) ? 0 : 1);
	},
});
