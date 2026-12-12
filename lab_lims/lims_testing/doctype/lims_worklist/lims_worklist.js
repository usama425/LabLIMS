frappe.ui.form.on("LIMS Worklist", {
	refresh(frm) {
		if (frm.is_new()) return;
		if (frm.doc.status !== "Completed") {
			frm.add_custom_button(__("Add Waiting Results"), () => frm.call("fill").then(() => frm.reload_doc()));
			if (frm.doc.import_file) frm.add_custom_button(__("Import Instrument Results"), () => frm.call("import_results").then((r) => { frappe.msgprint(__("{0} values filled, {1} lines skipped.", [r.message.filled, r.message.skipped])); frm.reload_doc(); })).addClass("btn-primary");
		}
		frm.add_custom_button(__("Open on the Bench"), () => {
			frappe.route_options = { worklist: frm.doc.name };
			frappe.set_route("lims-bench");
		});
		frm.add_custom_button(__("Worklist Sheet"), () => frappe.utils.print("LIMS Worklist", frm.doc.name, "LIMS Worklist Sheet"), __("Print"));
	},
});
