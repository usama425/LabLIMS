frappe.pages["lims-reception"].on_page_load = (wrapper) => {
	const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Sample Reception"), single_column: true });
	wrapper.reception = new lab_lims.Reception(page);
};

lab_lims.Reception = class Reception {
	constructor(page) {
		this.page = page;
		this.feed = [];
		this.condition = page.add_field({
			fieldname: "condition",
			label: __("Condition"),
			fieldtype: "Select",
			options: ["Acceptable", "Haemolysed", "Lipaemic", "Icteric", "Clotted", "Insufficient", "Leaking", "Wrong Container", "Unlabelled"].map((v) => ({ value: v, label: __(v) })),
			default: "Acceptable",
		});
		page.set_primary_action(__("New Order"), () => frappe.new_doc("LIMS Order"), "add");
		page.add_inner_button(__("Awaiting Collection"), () => frappe.set_route("List", "LIMS Sample", { status: "Awaiting Collection" }));
		this.$root = $(`<div>
			<div class="lims-scan">
				<input class="form-control input-lg lims-code" placeholder="${__("Scan or type a sample number")}" autocomplete="off">
				<button class="btn btn-primary lims-go">${__("Receive")}</button>
				<button class="btn btn-default lims-cam">${__("Camera")}</button>
			</div>
			<p class="text-muted small">${__("Set the condition before scanning a specimen that is not acceptable: it will be rejected and a new sample requested.")}</p>
			<div class="lims-feed"></div>
		</div>`).appendTo(page.main);
		this.$code = this.$root.find(".lims-code");
		this.$code.on("keydown", (e) => e.key === "Enter" && this.scan());
		this.$root.find(".lims-go").on("click", () => this.scan());
		this.$root.find(".lims-cam").on("click", () => lab_lims.camera((c) => this.scan(c)));
	}

	scan(code) {
		code = (code || this.$code.val() || "").trim();
		this.$code.val("").focus();
		if (!code) return;
		const condition = this.condition.get_value() || "Acceptable";
		lab_lims.call("receive", { code, condition }).then((r) => {
			this.feed.unshift(r);
			if (condition !== "Acceptable") this.condition.set_value("Acceptable");
			if (frappe.utils.play_sound) frappe.utils.play_sound(r.ok && r.status === "Received" ? "submit" : "error");
			this.render();
		});
	}

	render() {
		const e = lab_lims.e;
		this.$root.find(".lims-feed").html(
			lab_lims.table(
				[
					{ label: __("Sample"), html: (r) => (r.sample ? lab_lims.link("LIMS Sample", r.sample) : e(r.code)) },
					{ label: __("Result"), html: (r) => (r.ok ? lab_lims.pill(r.status) : `<span class="text-danger">${e(r.message)}</span>`) },
					{ label: __("Tests"), html: (r) => e(r.tests || "") },
					{ label: __("Next"), html: (r) => (r.new_sample ? __("Collect again: {0}", [lab_lims.link("LIMS Sample", r.new_sample)]) : r.results ? __("{0} results opened", [r.results.length]) : "") },
				],
				this.feed,
				__("Scanned samples appear here.")
			)
		);
	}
};
