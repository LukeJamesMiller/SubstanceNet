# Questions

## Q-001 (open)

Asked: 2026-12-02

Question: Are the separate [Census Data API terms](https://www.census.gov/data/developers/about/terms-of-service.html) acceptable for the alternate API route to row 2, Census county population estimates?

Options: (a) Do not authorize the API agreement for row 2. Both the county totals and the suggested county age, sex, and race files are available without it. (b) Authorize the agreement for row 2. It says, “You may not modify or falsely represent content accessed through the API and still claim the source is the Census Bureau.” It also says, “You agree to indemnify and hold harmless the Census Bureau, its contractors, employees, agents, and the like from and against any and all claims and expenses including attorney's fees, arising out of your use of the API, including but not limited to violation of this Agreement.” Approval would not itself make the API test possible. The [published route](https://www.census.gov/data/developers/data-sets/popest-popproj/popest.html) requires a personal key in the URL. The exact request address would disclose that key. No API request can be made that way. A test would still need a permitted credential transport, a readable robots policy, and a key from Luke in `CENSUS_API_KEY`.

Recommendation: (a). Two public file requests already returned the requested products. Neither file needs an agreement or a credential.

Blocked: Acceptance of the API agreement for row 2. No bulk file access or other candidate access test waits on this decision.

Done meanwhile: Verified both District of Columbia files for Vintage 2025. Saved the API terms without accepting them. Recorded the reply to the API robots request. Did not register for a key.

Ruling:
