frappe.ui.form.on("LIMS Sample", {
	refresh(frm) {
		if (frm.is_new()) return;
		const s = frm.doc.status;
		frm.add_custom_button(__("Label"), () => frappe.utils.print("LIMS Sample", frm.doc.name, "LIMS Sample Label"), __("Print"));
		frm.add_custom_button(__("Chain of Custody"), () => frappe.utils.print("LIMS Sample", frm.doc.name, "LIMS Chain of Custody"), __("Print"));
		if (s === "Awaiting Collection") frm.add_custom_button(__("Collected"), () => frm.call("collect").then(() => frm.reload_doc())).addClass("btn-primary");
		if (s === "Collected") frm.add_custom_button(__("Receive"), () => lab_lims.receive_dialog(frm.doc.name, () => frm.reload_doc())).addClass("btn-primary");
		if (["Received", "In Process"].includes(s)) {
			frm.add_custom_button(__("Aliquots"), () => frappe.prompt({ fieldname: "count", fieldtype: "Int", label: __("How Many"), default: 1, reqd: 1 }, (v) => frm.call("make_aliquots", v).then(() => frm.reload_doc())), __("Actions"));
			frm.add_custom_button(__("Store"), () => frappe.prompt({ fieldname: "location", fieldtype: "Data", label: __("Rack / Fridge / Position"), reqd: 1 }, (v) => frm.call("store", v).then(() => frm.reload_doc())), __("Actions"));
		}
		if (["Received", "In Process", "Stored"].includes(s)) {
			frm.add_custom_button(__("Move"), () =>
				frappe.prompt([{ fieldname: "location", fieldtype: "Data", label: __("To"), reqd: 1 }, { fieldname: "note", fieldtype: "Data", label: __("Note") }], (v) => frm.call("move", v).then(() => frm.reload_doc()))
			, __("Actions"));
		}
		if (["Received", "In Process", "Stored", "Rejected"].includes(s)) {
			frm.add_custom_button(__("Dispose"), () => frappe.prompt({ fieldname: "note", fieldtype: "Data", label: __("Note") }, (v) => frm.call("dispose", v).then(() => frm.reload_doc())), __("Actions"));
		}
		if (frm.doc.stability_expires && !["Disposed", "Rejected"].includes(s) && frappe.datetime.now_datetime() > frm.doc.stability_expires) {
			frm.dashboard.set_headline_alert(`${lab_lims.pill("Expired")} ${__("Past its stability window since {0}", [frappe.datetime.str_to_user(frm.doc.stability_expires)])}`);
		}
	},
});
