frappe.ui.form.on("LIMS Order", {
	setup(frm) {
		frm.set_query("test", "tests", () => ({ filters: { is_active: 1 } }));
	},
	refresh(frm) {
		if (frm.is_new()) return;
		const s = frm.doc.status;
		frm.add_custom_button(__("Sample Labels"), () => frappe.utils.print("LIMS Order", frm.doc.name, "LIMS Sample Labels"), __("Print"));
		if (["Reported", "Partly Reported"].includes(s)) {
			frm.add_custom_button(__("Lab Report"), () => frappe.utils.print("LIMS Order", frm.doc.name, "LIMS Lab Report"), __("Print"));
			frm.add_custom_button(__("Email Report"), () => frm.call("send_report"), __("Actions"));
		}
		if (!["Cancelled", "Reported"].includes(s)) {
			frm.add_custom_button(__("Cancel Order"), () =>
				frappe.prompt({ fieldname: "reason", fieldtype: "Small Text", label: __("Reason"), reqd: 1 }, (v) => frm.call("cancel_order", v).then(() => frm.reload_doc()))
			, __("Actions"));
		}
		frm.add_custom_button(__("Results"), () => frappe.set_route("List", "LIMS Result", { order: frm.doc.name }), __("View"));
		frm.call("samples_list").then((r) => {
			const rows = r.message || [];
			const html = lab_lims.table(
				[
					{ label: __("Sample"), html: (x) => lab_lims.link("LIMS Sample", x.name) },
					{ label: __("Specimen"), html: (x) => `${lab_lims.e(x.specimen_type)} <span class="text-muted">${lab_lims.e(x.container || "")}</span>` },
					{ label: __("Tests"), field: "tests_summary" },
					{ label: __("Status"), html: (x) => lab_lims.pill(x.status) },
					{
						label: "",
						html: (x) =>
							x.status === "Awaiting Collection"
								? `<button class="btn btn-xs btn-default lims-collect" data-s="${lab_lims.e(x.name)}">${__("Collected")}</button>`
								: x.status === "Collected"
								? `<button class="btn btn-xs btn-primary lims-receive" data-s="${lab_lims.e(x.name)}">${__("Receive")}</button>`
								: "",
					},
				],
				rows,
				__("No samples yet.")
			);
			const $s = frm.dashboard.add_section(html, __("Samples"));
			$s.find(".lims-collect").on("click", (ev) => lab_lims.doc_call("LIMS Sample", $(ev.currentTarget).data("s"), "collect").then(() => frm.reload_doc()));
			$s.find(".lims-receive").on("click", (ev) => lab_lims.receive_dialog($(ev.currentTarget).data("s"), () => frm.reload_doc()));
		});
		if (frm.doc.tat_status) frm.dashboard.set_headline_alert(`${__("Turnaround")}: ${lab_lims.pill(frm.doc.tat_status)} ${frm.doc.due_at ? __("due {0}", [frappe.datetime.str_to_user(frm.doc.due_at)]) : ""}`);
	},
});

lab_lims.receive_dialog = (sample, after) =>
	frappe.prompt(
		[
			{ fieldname: "condition", fieldtype: "Select", label: __("Condition"), options: ["Acceptable", "Haemolysed", "Lipaemic", "Icteric", "Clotted", "Insufficient", "Leaking", "Wrong Container", "Unlabelled"], default: "Acceptable", reqd: 1 },
			{ fieldname: "note", fieldtype: "Data", label: __("Note") },
		],
		(v) =>
			lab_lims.doc_call("LIMS Sample", sample, "receive", v).then((r) => {
				frappe.show_alert({ message: r.status === "Rejected" ? __("Rejected: collect again as {0}", [r.new_sample]) : __("Received"), indicator: r.status === "Rejected" ? "red" : "green" });
				after && after();
			}),
		__("Receive {0}", [sample]),
		__("Receive")
	);
