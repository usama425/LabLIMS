frappe.ui.form.on("LIMS QC Material", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("Levey-Jennings Chart"), () => {
			frappe.route_options = { material: frm.doc.name };
			frappe.set_route("lims-qc-chart");
		});
	},
});
