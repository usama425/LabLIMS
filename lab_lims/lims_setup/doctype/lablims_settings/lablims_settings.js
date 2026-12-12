frappe.ui.form.on("LabLIMS Settings", {
	refresh(frm) {
		frm.add_custom_button(__("Load Demo Data"), () =>
			frappe.confirm(__("Create demo analytes, tests, instruments, QC materials and runs, reagents, patients and orders taken from collection to authorised reports?"), () =>
				frappe.call({ method: "lab_lims.api.load_demo", freeze: true, freeze_message: __("Creating demo data...") }).then((r) => frappe.msgprint(r.message))
			)
		);
		frm.add_custom_button(__("Run Scheduled Checks Now"), () => frappe.call({ method: "lab_lims.api.run_checks", freeze: true }).then(() => frappe.show_alert({ message: __("Done"), indicator: "green" })));
	},
});
