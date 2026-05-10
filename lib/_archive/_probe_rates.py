"""Probe the canada.ca rate pages and confirm what's scrapable for federal/provincial brackets,
CPP/EI, and indexed amounts."""
from curl_cffi import requests
import re

PAGES = {
    "federal_brackets": "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/canadian-income-tax-rates-individuals-current-previous-years.html",
    "cpp": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/canada-pension-plan-cpp/cpp-contribution-rates-maximums-exemptions.html",
    "ei": "https://www.canada.ca/en/revenue-agency/services/tax/businesses/topics/payroll/payroll-deductions-contributions/employment-insurance-ei/ei-premium-rates-maximums.html",
    "indexation": "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/adjustment-personal-income-tax-benefit-amounts.html",
    "indexation_alt": "https://www.canada.ca/en/revenue-agency/services/tax/individuals/topics/about-your-tax-return/tax-return/completing-a-tax-return/deductions-credits-expenses/indexation-adjustment-personal-income-tax-amounts.html",
    "provincial_rates_table": "https://www.canada.ca/en/revenue-agency/services/tax/individuals/frequently-asked-questions-individuals/canadian-income-tax-rates-individuals-current-previous-years.html",
}

for name, url in PAGES.items():
    try:
        r = requests.get(url, impersonate="chrome", timeout=30, allow_redirects=True)
        ctype = r.headers.get("content-type", "")
        size = len(r.content)
        # count tables and table rows on the page
        tables = len(re.findall(r"(?is)<table[^>]*>", r.text))
        rows = len(re.findall(r"(?is)<tr[^>]*>", r.text))
        # search for some key terms
        has_federal_brackets = "Federal income tax rates" in r.text or "Federal tax bracket" in r.text
        has_year_headings = bool(re.search(r"\b20(2[0-5]|19)\b", r.text))
        print(f"{name:<30} {r.status_code} {size:>9,}b  tables={tables:>2} rows={rows:>3}  fed={has_federal_brackets} year={has_year_headings}")
        print(f"  -> {r.url}")
    except Exception as e:
        print(f"{name}: ERR {e}")
