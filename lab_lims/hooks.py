app_name = "lab_lims"
app_title = "LabLIMS"
app_publisher = "Usama Abdullah"
app_description = "Laboratory information system: orders, barcoded samples with chain of custody, results with reference ranges and critical values, verification and authorisation, Westgard QC, instruments, reagents, turnaround tracking and a report portal"
app_email = "uabdullah425@gmail.com"
app_license = "MIT"
required_apps = ["frappe"]

add_to_apps_screen = [
	{
		"name": "lab_lims",
		"logo": "/assets/lab_lims/images/lablims-logo.svg",
		"title": "LabLIMS",
		"route": "/desk/lablims",
		"has_permission": "lab_lims.utils.roles.has_app_permission",
	}
]

# Assets
app_include_css = "/assets/lab_lims/css/lab_lims.css"
app_include_js = "/assets/lab_lims/js/lab_lims.js"
web_include_css = "/assets/lab_lims/css/lab_lims_web.css"

# Installation
after_install = "lab_lims.install.after_install"
after_migrate = "lab_lims.install.after_migrate"
before_uninstall = "lab_lims.install.before_uninstall"
before_tests = "lab_lims.install.before_tests"

# Reports reach patients and clients through a private link with a token
website_route_rules = [{"from_route": "/lab-report/<token>", "to_route": "lab-report"}]

scheduler_events = {
	# At Risk and Late turnaround flags
	"hourly": ["lab_lims.tasks.hourly"],
	# calibrations due, reagent expiry and stock, samples due for disposal
	"daily": ["lab_lims.tasks.daily"],
}

jinja = {"methods": ["lab_lims.utils.labels.lims_barcode", "lab_lims.utils.labels.lims_released"]}
