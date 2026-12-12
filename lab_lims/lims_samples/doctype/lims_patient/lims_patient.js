frappe.ui.form.on("LIMS Patient", {
	refresh(frm) {
		if (frm.is_new()) return;
		frm.add_custom_button(__("New Order"), () => frappe.new_doc("LIMS Order", { patient: frm.doc.name })).addClass("btn-primary");
		frm.add_custom_button(__("Orders"), () => frappe.set_route("List", "LIMS Order", { patient: frm.doc.name }), __("View"));
		frm.add_custom_button(__("Trend"), () =>
			frappe.prompt({ fieldname: "analyte", fieldtype: "Link", options: "LIMS Analyte", label: __("Analyte"), reqd: 1 }, (v) =>
				frm.call("history", v).then((r) => {
					const rows = (r.message || []).filter((x) => !isNaN(parseFloat(x.value)));
					if (!rows.length) return frappe.msgprint(__("No numeric results for this analyte yet."));
					const d = new frappe.ui.Dialog({ title: __("Trend: {0}", [v.analyte]), size: "large" });
					d.show();
					new frappe.Chart(d.body, { type: "line", height: 280, data: { labels: rows.map((x) => frappe.datetime.str_to_user(x.at).slice(0, 10)), datasets: [{ name: v.analyte, values: rows.map((x) => parseFloat(x.value)) }] }, colors: ["#7c3aed"] });
				})
			)
		, __("View"));
	},
});
