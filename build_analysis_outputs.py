#!/usr/bin/env python3

import csv
import re
from collections import defaultdict
from pathlib import Path

import toc_structure


ROOT = Path(__file__).resolve().parent
INPUT_FILES = {
    "2022": ROOT / "2022-first-pass-inventory.csv",
    "2023": ROOT / "2023-first-pass-inventory.csv",
    "2024": ROOT / "2024-first-pass-inventory.csv",
    "2025": ROOT / "2025-first-pass-inventory.csv",
    "2026": ROOT / "2026-first-pass-inventory.csv",
}
OUTPUT_FILES = {
    "2022": ROOT / "2022-enriched-inventory.csv",
    "2023": ROOT / "2023-cleaned-enriched-inventory.csv",
    "2024": ROOT / "2024-cleaned-enriched-inventory.csv",
    "2025": ROOT / "2025-cleaned-enriched-inventory.csv",
    "2026": ROOT / "2026-cleaned-enriched-inventory.csv",
}
OUTPUT_MEMO = ROOT / "analysis-update.txt"

HEADERISH_2023 = {
    "THE NEW YORK HOUSING COMPACT",
    "FOR MENTAL HEALTH",
    "SYSTEM FOR NEW YORK’S FUTURE",
    "AND ENVIRONMENTAL FUTURE",
    "WITH THE COST OF LIVING",
    "EDUCATION",
    "NEW YORK STATE BUSINESSES",
    "AGRICULTURAL SECTOR",
    "EQUITABLE CHILD CARE SYSTEM",
    "TRANSPORTATION SAFETY, EQUITY, AND EFFICIENCY",
    "GOVERNMENT: THE CUSTOMER EXPERIENCE",
    "GOVERNMENT: AGENCY OPERATIONS",
}
# 10/17/26: commit adc949e had listed the five 2023 mental health chapter items above as headers; they are real
# commitments (2023 book pp.55-64), so they were restored.

TITLE_FIXES_2022 = {
    "Deliver the LIRR Third Track Project Under Budget and On-Schedule by the End of 2022 New Transportation and Infrastructure Priorities": "Deliver the LIRR Third Track Project Under Budget and On-Schedule by the End of 2022",
    "Create a World-Class Battery Research and Manufacturing Center at Binghamton University 103": "Create a World-Class Battery Research and Manufacturing Center at Binghamton University",
}

TITLE_FIXES_2023 = {
    "Create Greater Opportunities toConvert Office Spaces to Residential Housing": "Create Greater Opportunities to Convert Office Spaces to Residential Housing",
    "IncreaseOperationalCapacityforInpatient Psychiatric Treatment By 1,000 Beds": "Increase Operational Capacity for Inpatient Psychiatric Treatment by 1,000 Beds",
    "Create 3,500 New HousingUnits for Individuals with Mental Illness": "Create 3,500 New Housing Units for Individuals with Mental Illness",
    "Expand the Medicaid Buy-in Program for New Yorkers withDisabilities": "Expand the Medicaid Buy-In Program for New Yorkers with Disabilities",
    "Strengthen New York’s Public Health Emergency ReadinessCapacity": "Strengthen New York’s Public Health Emergency Readiness Capacity",
    "Meet New York’s Climate Goals with a “Cap-and- Invest” Program That Prioritizes Affordability": "Meet New York’s Climate Goals with a \"Cap-and-Invest\" Program That Prioritizes Affordability",
    "MatchFederal Technology Innovation Funding": "Match Federal Technology Innovation Funding",
    "Support “Scratch” Cooking Facilities forSchool Food": "Support \"Scratch\" Cooking Facilities for School Food",
    "Reinvigorate the Interagency Coordinating Council forServices to Persons whoare Deaf, Deafblind, or Hard of Hearing": "Reinvigorate the Interagency Coordinating Council for Services to Persons Who Are Deaf, Deafblind, or Hard of Hearing",
    "SpurTransportation Innovation Upstate": "Spur Transportation Innovation Upstate",
    "Clean Up “Forever Chemicals": "Clean Up \"Forever Chemicals\"",
}

TITLE_FIXES_LATER = {
    "2024 State of the State Reduce Gun Violence Through a Public Health Approach": "Reduce Gun Violence Through a Public Health Approach",
}

AGENCY_FIXES = {
    "Department of Health": "DOH",
    "Department of Transportation": "DOT",
    "Department of Labor": "DOL",
    "Department of Environmental Conservation": "DEC",
    "Homes and Community Renewal": "HCR",
    "State Education Department": "SED",
    "Department of Veterans’ Services": "Department of Veterans' Services",
}

THEME_RULES = [
    ("labor_affordability_general", ["inflation rebate", "inflation rebates", "inflation refund", "salt deduction", "federal tax relief", "child tax credit", "tips", "student loan refinancing", "student loans", "wage theft", "workers' compensation fraud"]),
    ("aging_master_plan", ["master plan for aging"]),
    ("aging_long_term_care", ["aging services", "long-term care", "older new yorkers", "age with dignity", "aging"]),
    ("transit_oriented_housing", ["near transit", "transit-oriented"]),
    ("office_conversion", ["office spaces to residential", "office conversion", "hotel conversion", "offices to residential"]),
    ("basement_apartments", ["basement apartments"]),
    ("mental_health_supportive_housing", ["mental illness", "supportive housing"]),
    ("housing_supply", ["housing compact", "home construction", "build and rehabilitate housing", "new housing", "residential capacity"]),
    ("tenant_protection", ["tenant protection"]),
    ("housing_planning_governance", ["housing planning office", "statewide database to promote transparency", "planning and infrastructure needs", "remove obstacles to housing approvals"]),
    ("lead_remediation_housing", ["lead poisoning", "lead remediation"]),
    ("mental_health_youth", ["school-aged children", "youth mental health"]),
    ("mental_health_insurance", ["mental health services", "insurance coverage for mental health"]),
    ("psychiatric_capacity", ["psychiatric treatment", "inpatient psychiatric", "beds"]),
    ("alternatives_reentry", ["alternatives to incarceration", "reentry"]),
    ("gun_violence", ["gun violence", "gun involved violence", "violent crime"]),
    ("state_police_capacity", ["state police", "academy classes", "prosecutors", "task forces"]),
    ("discovery_bail", ["discovery reform", "bail laws"]),
    ("cyber_emergency_response", ["cyber", "fire service", "emergency response"]),
    ("health_system_planning", ["commission on the future of health care", "health care technology capital program"]),
    ("health_care_capital", ["health care capital", "wadsworth laboratories"]),
    ("health_care_workforce_regulation", ["traveling nurse", "approval processes of health care projects", "allow health care providers to do more"]),
    ("medicaid_coverage", ["medicaid", "essential plan"]),
    ("primary_care_and_ems", ["primary care", "emergency medical services", "medical transportation"]),
    ("opioid_response", ["opioid"]),
    ("public_health_readiness", ["public health emergency readiness", "health reporting systems"]),
    ("cap_and_invest", ["cap-and-invest"]),
    ("energy_affordability", ["energy more affordable", "just energy transition"]),
    ("building_decarbonization", ["buildings more sustainable", "building emissions", "energy-independent"]),
    ("transport_electrification", ["transportation electrification", "ev charging", "school buses"]),
    ("recycling_waste", ["recycling", "waste", "toxics in packaging"]),
    ("water_quality", ["water quality", "clean water"]),
    ("minimum_wage", ["minimum wage"]),
    ("public_education_funding", ["public education", "prekindergarten", "foundation aid", "universal school meals", "school meals", "free breakfast and lunch"]),
    ("tutoring_learning_loss", ["tutoring", "learning loss"]),
    ("college_workforce_pathways", ["early college", "p-tech", "community colleges", "high school-college-workforce", "suny", "tuition assistance program", "tap eligibility", "state longitudinal data system", "education and workforce outcomes", "apprenticeships", "pre-apprenticeships", "high-demand occupations"]),
    ("semiconductor_economic_development", ["semiconductor"]),
    ("technology_innovation_economic_development", ["technology innovation", "cell and gene therapy", "supply chain resiliency", "artificial intelligence technical assistance", "artificial intelligence pipeline", "startups", "underrepresented startups"]),
    ("food_access_agriculture", ["food access", "urban agriculture", "school food", "agriculture", "food banks", "pantries", "snap", "summer meal", "maple industry", "dairy industry", "fiber production"]),
    ("reproductive_rights", ["reproductive", "abortion", "contraception", "equal rights amendment"]),
    ("disability_inclusion", ["disabilities", "deaf", "deafblind", "hard of hearing"]),
    ("immigrant_support", ["new americans", "refugee", "immigrants"]),
    ("older_lgbtq_housing", ["older lgbtq"]),
    ("veterans_services", ["veterans", "military cultural competency"]),
    ("child_care_access", ["child care", "early childhood", "child and dependent care tax credit", "early education", "playgrounds", "get offline get outside", "ny swims", "learn-to-swim", "child drowning", "books from dolly parton", "imagination library"]),
    ("mta_service_and_finance", ["mta", "city ticket", "interborough express", "subway", "platform edge barriers", "police on platforms"]),
    ("street_safety", ["speed limit", "high risk drivers", "dangerous vehicles", "secondary crashes", "dwi", "drugged driving", "bike lanes", "e-bikes", "crosswalks", "school intersections", "work zones", "motorcycle licensing"]),
    ("digital_government", ["customer experience", "benefits participation", "e-signature", "one id", "call wait times", "digital and design teams", "digital innovation", "smart technology", "ai-generated content", "private data", "elections from misleading or deceptive ai content"]),
    ("public_safety_general", ["law enforcement technology", "crime analysis centers", "crime labs", "police training academies", "mass violence events", "violent crime", "victim compensation", "orders of protection", "child victims of crime", "child advocacy centers", "first responders", "firefighters", "protective gear", "justice system", "community-led violence prevention"]),
    ("equity_general", ["sexual assault", "gender-based violence", "survivor-led victim assistance", "safe access to worship", "safe access to healthcare", "constitutional violations", "federal officers"]),
    ("tenant_protection", ["rent-regulated tenants", "rent-regulated housing", "home appraisal discrimination", "institutional investor", "security deposit protections", "algorithm-enabled rent price fixing", "captive insurance", "mitchell-lama", "elder financial exploitation"]),
    ("housing_supply", ["down payment assistance", "homebuyer tax incentive", "pro-housing", "mixed-income revolving loan fund", "low income housing credits", "historic tax credits", "vacant properties into housing", "land banks", "manufactured homes park", "let them build", "build housing we need", "underutilized sites"]),
    ("building_decarbonization", ["empower+", "weatherization assistance program", "energy efficiency", "upgrade homes", "utilities omnibus", "utility regulation", "ratepayers", "energy affordability program", "electric grid", "data centers", "interconnections", "utility shutoffs", "energy cost burden", "utility bills"]),
    ("climate_general", ["parks", "high falls state park", "niagara gorge", "world cup legacy investment fund", "community centers", "lead out"]),
    ("economic_development_general", ["local economic development", "downtown revitalization", "new york forward", "authorities budget office", "idas"]),
    ("government_operations_general", ["critical infrastructure projects", "faster decisions", "clear timelines", "environmental impact statements", "review timelines", "permitting processes", "permitting academy", "government work better", "outdated and burdensome regulations", "streamlining public procurement", "expediting major state infrastructure projects", "making every new yorker count"]),
    ("government_general", ["algorithmic price discrimination", "returns and refunds", "buy now pay later", "subscription cancellation", "subscription renewal", "overdraft", "non-sufficient funds fees", "energy service companies", "misleading discounts", "misleading discount", "illegal vape enforcement"]),
]

STOPWORDS = {
    "a", "an", "the", "and", "or", "for", "to", "of", "in", "on", "our", "new", "york",
    "state", "with", "all", "that", "through", "into", "from", "by", "at", "as", "up",
    "make", "create", "establish", "launch", "expand", "improve", "support", "provide",
    "increase", "ensure", "build", "develop", "advance", "protect", "continue", "allow",
}

BINARY_PREFIXES = {
    "establish": "established",
    "create": "created",
    "launch": "launched",
    "authorize": "authorized",
    "allow": "authorized",
    "adopt": "adopted",
    "designate": "designated",
    "enact": "enacted",
    "issue": "issued",
    "reinvigorate": "reinvigorated",
    "directly admit": "implemented",
}

MANUAL_MATCHES = {
    "Ensure Access to Aging Services and High-Quality Long-Term Care": {
        "prior_title": "Establish a State Master Plan for Aging",
        "relation": "follow_on",
        "basis": "manual override: 2023 text explicitly references the statewide Master Plan for Aging launched in 2022",
    },
}

MANUAL_ROW_OVERRIDES = {
    "Invest in New York State's Recreation Infrastructure": {
        "lead_agency": "DEC",
        "supporting_agencies": "",
        "overlap_theme": "climate_general",
    },
    "Provide $100 Million of Relief for 195,000 Small Businesses": {
        "overlap_theme": "economic_development_general",
    },
    "Accelerate $1.2 Billion in Middle-Class Tax Cuts for 6 Million New Yorkers": {
        "overlap_theme": "labor_affordability_general",
    },
    "Deliver a $1 Billion Property Tax Rebate for More Than 2 Million New York Families": {
        "overlap_theme": "labor_affordability_general",
    },
    "Expand the State’s Technology Talent Pipeline": {
        "overlap_theme": "technology_innovation_economic_development",
    },
    "Refocus Parole Officers on Career Planning and Job Placement": {
        "overlap_theme": "alternatives_reentry",
    },
    "Enable Voluntary, Private-Sector, In-Prison Employment Opportunities that Pay a Good Wage": {
        "overlap_theme": "alternatives_reentry",
    },
    "Expand Vocational, Job Readiness, and Re-Entry Programs": {
        "overlap_theme": "alternatives_reentry",
    },
    "Allow for Educational Release as an Earned, Re-Entry Opportunity": {
        "overlap_theme": "alternatives_reentry",
    },
    "Pass the Clean Slate Act": {
        "overlap_theme": "alternatives_reentry",
    },
    "Pilot a New Approach to Transitional Housing for Post-Incarceration Individuals": {
        "overlap_theme": "alternatives_reentry",
    },
    "Eliminate Outdated Supervision Fees to Reduce Barriers for Individuals Returning to Society After Incarceration": {
        "overlap_theme": "alternatives_reentry",
    },
    "Fully Staff the Parole Board and Prohibit Outside Employment for Board Members": {
        "overlap_theme": "alternatives_reentry",
    },
    "Facilitate Access to ID Cards and Other Vital Records to Enhance Opportunities for Released Persons": {
        "overlap_theme": "alternatives_reentry",
    },
    "Automate Debt Forgiveness for State Employees": {
        "overlap_theme": "labor_affordability_general",
    },
    "Protect Consumers from Healthcare Provider Misinformation": {
        "overlap_theme": "health_care_general",
    },
    "Create the Pharmacy Benefits Bureau to Lower the Cost of Prescription Drugs": {
        "overlap_theme": "health_care_general",
    },
    "Strengthen the Statewide Office of Financial Inclusion and Empowerment": {
        "overlap_theme": "government_general",
    },
    "Enhance the UI Benefit Banking Program to Help New Yorkers Receive Their Unemployment Insurance Benefits": {
        "overlap_theme": "labor_affordability_general",
    },
    "Create the Conditions to Attract and Grow Businesses": {
        "overlap_theme": "economic_development_general",
    },
    "Invest in Shovel-Ready Sites to Attract Businesses": {
        "overlap_theme": "economic_development_general",
    },
    "Create One Network for Regional Advanced Manufacturing Partnerships (ON-RAMP)": {
        "overlap_theme": "college_workforce_pathways",
    },
    "Transform Blighted Communities": {
        "overlap_theme": "economic_development_general",
    },
    "Expand Localities' Access to DASNY Construction Services": {
        "overlap_theme": "government_operations_general",
    },
    "Empower Small Business": {
        "overlap_theme": "economic_development_general",
    },
    "Help Small Businesses Navigate Environmental Regulations": {
        "overlap_theme": "economic_development_general",
    },
    "Create New Avenues for Immigrant Entrepreneurs": {
        "overlap_theme": "immigrant_support",
    },
    "Require Paid Breaks for Breast Milk Expression in the Workplace": {
        "overlap_theme": "labor_affordability_general",
    },
    "Promote Economic Growth Through Investment in the Arts": {
        "overlap_theme": "economic_development_general",
    },
    "Bolster Workforce Development": {
        "overlap_theme": "labor_affordability_general",
    },
    "Establish an Office of Workforce Data and Research": {
        "overlap_theme": "labor_affordability_general",
    },
    "Expand the Teacher Ambassador Program": {
        "overlap_theme": "education_general",
    },
    "Protect New York's Workers": {
        "overlap_theme": "labor_affordability_general",
    },
    "Create and Distribute a Youth Workers Bill of Rights": {
        "overlap_theme": "labor_affordability_general",
    },
    "Expand Recovery of Stolen Wages": {
        "overlap_theme": "labor_affordability_general",
    },
    "Protect Outdoor Workers from Extreme Weather Hazards": {
        "overlap_theme": "labor_affordability_general",
    },
    "Help Small Businesses Navigate Environmental Regulations": {
        "lead_agency": "DEC",
        "supporting_agencies": "Empire State Development",
        "overlap_theme": "economic_development_general",
    },
    "Increase Opportunities for Minority- and Women-Owned Business Enterprises in State Procurement": {
        "lead_agency": "Empire State Development",
        "supporting_agencies": "",
        "overlap_theme": "economic_development_general",
    },
    "Protecting Farmers from the Disruption of Federal Tariffs": {
        "lead_agency": "Agriculture & Markets",
        "supporting_agencies": "",
        "overlap_theme": "food_access_agriculture",
    },
    "Ensure New Yorkers Don't Get Buried by Medical Debt": {
        "lead_agency": "DOH",
        "supporting_agencies": "DFS",
        "overlap_theme": "health_care_general",
    },
    "Implement Over-The-Counter Contraception Access": {
        "lead_agency": "DOH",
        "supporting_agencies": "",
        "overlap_theme": "reproductive_rights",
    },
    "Enact the Equal Rights Amendment": {
        "lead_agency": "Division of Human Rights",
        "supporting_agencies": "",
        "overlap_theme": "reproductive_rights",
    },
    "Recruit the Next Generation of Public Servants": {
        "overlap_theme": "government_operations_general",
    },
    "Invest in Effective Student Debt Assistance Programs": {
        "overlap_theme": "education_general",
    },
    "Help More New Yorkers Move Between Education and Career": {
        "overlap_theme": "labor_affordability_general",
    },
    "Overhaul the State’s Workforce Development Efforts to Focus on Region-Specific Employment Needs": {
        "overlap_theme": "labor_affordability_general",
    },
    "Increase Existing Tax Credits and Create a New Credit to Support Food Production": {
        "overlap_theme": "food_access_agriculture",
    },
    "Make New York State Higher Education Services Corporation Loan Forgiveness Awards Tax Exempt": {
        "overlap_theme": "education_general",
    },
    "Protect and Strengthen Workers’ Rights": {
        "overlap_theme": "labor_affordability_general",
    },
}


def read_csv(path):
    with path.open(newline="") as handle:
        return list(csv.DictReader(handle))


def normalize_whitespace(text):
    return re.sub(r"\s+", " ", text or "").strip()


def clean_2023_rows(rows):
    cleaned = []
    dropped = []
    for row in rows:
        title = normalize_whitespace(row["proposal_title"])
        if not row["section_bucket"]:
            dropped.append((title, "foreword/empty section"))
            continue
        if title in HEADERISH_2023:
            dropped.append((title, "section header"))
            continue
        if title == "deliver care":
            dropped.append((title, "wrapped subsection fragment"))
            continue
        row = dict(row)
        row["proposal_title"] = TITLE_FIXES_2023.get(title, title)
        row["subsection"] = normalize_whitespace(row["subsection"])
        if row["subsection"] == "Part IV-A: Transform how we pay for and":
            row["subsection"] = "Part IV-A: Transform how we pay for and deliver care"
        cleaned.append(row)
    return cleaned, dropped


def clean_2022_rows(rows):
    cleaned = []
    dropped = []
    for row in rows:
        title = normalize_whitespace(row["proposal_title"])
        row = dict(row)
        row["proposal_title"] = TITLE_FIXES_2022.get(title, title)
        row["subsection"] = normalize_whitespace(row["subsection"])
        cleaned.append(row)
    return cleaned, dropped


def clean_later_year_rows(rows, year):
    cleaned = []
    dropped = []
    exact_heading_titles = {
        "Standing up for New Yorkers",
        "Increasing Speed, Equity, and Efficiency in Capital Project Delivery",
        "Improving Efficiency of Government Processes",
        "Strengthening Our Digital Infrastructure",
        "Supporting the Youngest New Yorkers and their Families",
        "Protecting Workers",
        "Cutting Auto Insurance Costs",
        "Tackling Rising Home Insurance Costs",
        "Building Opportunities for Homeownership",
        "Unlocking Local Development",
        "Strengthening Investment in Communities",
        "Protecting Housing Affordability",
        "Advancing Student Learning and Supports",
        "Connecting Higher Education and Opportunity",
        "Strengthening Our Supports",
        "Building a More Inclusive State",
        "Protect Vulnerable Populations from Cyber Crime",
        "Protecting Renters and Rent-Stabilized Housing",
        "Building More Housing",
        "Promoting Youth Mental Health",
        "Improving Healthcare Coverage, Access, and Affordability",
        "Improving Equity in Public Health",
        "Trafficking",
        "Continue Commitment to Child Care Access",
        "Create Conditions for Better Outcomes",
        "Support Re-Entry and Reduce Recidivism",
        "Unlock Potential for New Housing",
        "Stand Up for Tenants and Homeowners",
        "Increase Access to Pre-Natal Care",
        "Improve Maternal Mental Health",
        "Improve Safety in the Water",
        "Protect New York's Infrastructure",
        "Make New York Greener",
        "Create the Conditions to Attract and Grow Businesses",
        "Empower Small Business",
        "Protect New York's Workers",
        "Support Lower-Income New Yorkers",
        "Commit to Indigenous Nations",
        "Commit to All New Yorkers with Disabilities",
        "Support New York Veterans",
        "Strengthen New York's Response to Discrimination and Hate",
        "Strengthen Services for LGBTQ+ New Yorkers",
        "Improve Access to Benefits and Services",
        "Help our Farmers",
        "Innovate in Agriculture",
        "Build Cyber Resilience",
        "Invest in Infrastructure",
        "Getting Around Safely and Equitably",
        "Restoring Trust and Confidence in the Legitimacy of the Justice System",
        "Driving Economic Development",
        "Launching ASCENT NY",
        "Ensuring Access to Abortion",
        "Improving the Health of All New Yorkers",
        "Helping Put Food on the Table",
        "Stopping Illegal Homegrown Guns",
        "Protecting Our Neighbors' Rights",
        "Safeguarding Our Roads",
        "Prioritizing Safety on the Subway",
        "Combating Crime and Ensuring Justice",
        "Improving Emergency and Disaster Response",
        "Upgrading Our Parks",
        "Strengthening Our Communities",
        "Improving Commutes and Travel",
        "Making Government Work Better",
        "Promoting Tech and Biotech",
        "Supporting Farmers and Manufacturers",
        "Investing in Communities",
        "Safeguarding Kids Online",
        "Empowering the Healthcare Workforce",
        "Investing in Older Adults",
        "Fostering Better Educational Opportunities",
        "Supporting our First Responders",
        "Protecting Pedestrians, Workers, Drivers, and Cyclists",
        "Tackling Utility Costs",
        "Strengthening the Healthcare Delivery System",
    }
    # Group headings read off the contents page itself: an entry with other entries nested under it organizes
    # proposals and is not one. This catches headings the hand list above never named (added 12/2/26).
    nested_headings = {toc_structure.normalize_title(title) for title in toc_structure.group_headings(year)}
    for row in rows:
        title = normalize_whitespace(row["proposal_title"])
        row = dict(row)
        row["proposal_title"] = TITLE_FIXES_LATER.get(title, title)
        row["subsection"] = normalize_whitespace(row["subsection"])
        normalized_title = row["proposal_title"]
        if toc_structure.normalize_title(normalized_title) in nested_headings:
            dropped.append((title, f"{year} group heading (has proposals nested under it in the contents)"))
            continue
        if not normalized_title:
            dropped.append((title, f"{year} empty row"))
            continue
        if normalized_title.startswith(f"{year} State of the State"):
            dropped.append((title, f"{year} source header"))
            continue
        if normalized_title.startswith("Chapter "):
            dropped.append((title, f"{year} chapter heading"))
            continue
        if normalized_title in exact_heading_titles:
            dropped.append((title, f"{year} subsection header"))
            continue
        if len(normalized_title) > 450:
            dropped.append((title, f"{year} foreword or intro spill"))
            continue
        if normalized_title.isupper() and len(normalized_title.split()) <= 8:
            dropped.append((title, f"{year} all-caps heading"))
            continue
        cleaned.append(row)
    return cleaned, dropped


def standardize_agencies(value):
    agencies = []
    for part in (value or "").split(";"):
        name = normalize_whitespace(part)
        if not name:
            continue
        agencies.append(AGENCY_FIXES.get(name, name))
    return "; ".join(agencies)


def infer_item_type(row):
    current = row["commitment_type"]
    title = row["proposal_title"].lower()
    if current == "other":
        if any(token in title for token in ["double ", "triple ", "increase ", "expand "]):
            return "program/policy"
        if any(token in title for token in ["secure the mta", "take high risk drivers off the road", "protect new yorkers from predatory banking fees"]):
            return "program/policy"
    return current


def infer_pathway(row):
    title = row["proposal_title"].lower()
    item_type = row["item_type_clean"]
    if item_type == "legislation/regulation":
        return "legislation_required"
    if any(token in title for token in ["tax credit", "funding", "grant", "capital", "investment", "reimbursement", "$"]):
        return "executive_budget"
    if any(token in title for token in ["establish", "create", "launch", "reinvigorate", "streamline and centralize", "simplify"]):
        return "executive_action"
    if any(token in title for token in ["authorize", "allow new york city", "enact", "index the minimum wage", "close the dwi loophole"]):
        return "legislation_required"
    return row["implementation_pathway"]


def infer_binary(title):
    lowered = title.lower()
    for prefix, unit in BINARY_PREFIXES.items():
        if lowered.startswith(prefix):
            return "yes", unit
    if any(lowered.startswith(prefix) for prefix in ["streamline", "simplify", "modernize", "protect", "expand", "improve", "increase", "reduce", "support", "secure", "strengthen"]):
        return "no", ""
    if any(token in lowered for token in ["master plan", "commission", "office of", "database", "program", "navigator", "one id"]):
        return "mixed", "implemented"
    return "no", ""


def infer_theme(row):
    title = row["proposal_title"].lower()
    subsection = row["subsection"].lower()
    body = normalize_whitespace(row.get("commitment_text", "")).lower()
    joined = f"{title} {subsection} {body}"
    for theme, needles in THEME_RULES:
        if any(contains_phrase(joined, needle) for needle in needles):
            return theme

    section = row["section_bucket"]
    fallback = {
        "Housing / homelessness": "housing_general",
        "Mental health": "mental_health_general",
        "Public safety / justice": "public_safety_general",
        "Public safety / gun violence": "public_safety_general",
        "Health care": "health_care_general",
        "Climate / energy / environment": "climate_general",
        "Labor / affordability": "labor_affordability_general",
        "Schools / higher education": "education_general",
        "Economic development / business": "economic_development_general",
        "Agriculture / food systems": "agriculture_general",
        "Equity / inclusion / social policy": "equity_general",
        "Equity / inclusion / veterans / immigrants": "equity_general",
        "Government / democracy": "government_general",
        "Child care": "child_care_access",
        "Government reform": "government_general",
        "Government workforce / operations": "government_operations_general",
        "Transportation / infrastructure": "transportation_general",
        "Government operations / customer experience": "government_operations_general",
        "Communities / infrastructure": "transportation_general",
        "Parks / recreation": "climate_general",
    }
    if section in fallback:
        return fallback[section]
    section_lower = section.lower()
    if "economic development" in section_lower or "business" in section_lower:
        return "economic_development_general"
    if "student" in section_lower or "education" in section_lower or "learn and thrive" in section_lower:
        return "education_general"
    if "child care" in section_lower or "families" in section_lower:
        return "child_care_access"
    if "health" in section_lower:
        return "health_care_general"
    if "government" in section_lower or "capital project delivery" in section_lower:
        return "government_operations_general"
    if "making new york more affordable" in section_lower:
        return "labor_affordability_general"
    if "helping our children thrive" in section_lower:
        return "education_general"
    if "investing in safety" in section_lower or "keeping new yorkers safe" in section_lower:
        return "public_safety_general"
    if "bringing jobs to new york" in section_lower or "building an economy that works for all" in section_lower:
        return "economic_development_general"
    if "growing housing to drive affordability" in section_lower:
        return "housing_general"
    if "cutting commutes" in section_lower:
        return "transportation_general"
    if "critical infrastructure" in section_lower:
        return "transportation_general"
    if "protecting consumers and workers" in section_lower:
        return "labor_affordability_general"
    if "protecting new york's consumers and workers" in section_lower:
        return "labor_affordability_general"
    if "supporting survivors" in section_lower:
        return "equity_general"
    if "energy future" in section_lower:
        return "energy_affordability"
    return "unclear"


# Agencies as the books name them. Full names are matched without regard to case; abbreviations are matched
# exactly as written, so "DEC" is the agency and "Dec." is not. Order matters only for display.
AGENCY_NAMES = [
    ("HCR", ["Homes and Community Renewal"], ["HCR"]),
    ("OMH", ["Office of Mental Health"], ["OMH"]),
    ("DOH", ["Department of Health", "Health Department"], ["DOH"]),
    ("DOL", ["Department of Labor"], ["DOL", "NYSDOL"]),
    ("DEC", ["Department of Environmental Conservation"], ["DEC"]),
    ("DFS", ["Department of Financial Services"], ["DFS"]),
    ("DCJS", ["Division of Criminal Justice Services"], ["DCJS"]),
    ("DOCCS", ["Department of Corrections and Community Supervision"], ["DOCCS"]),
    ("Department of Taxation and Finance", ["Department of Taxation and Finance", "Tax Department"], ["DTF"]),
    ("Agriculture & Markets", ["Department of Agriculture and Markets", "Agriculture and Markets", "Agriculture & Markets"], ["AGM"]),
    ("Empire State Development", ["Empire State Development"], ["ESD"]),
    ("OCFS", ["Office of Children and Family Services"], ["OCFS"]),
    ("SED", ["State Education Department"], ["SED", "NYSED"]),
    ("Higher Education Services Corporation", ["Higher Education Services Corporation"], ["HESC"]),
    ("DOT", ["Department of Transportation"], ["DOT", "NYSDOT"]),
    ("MTA", ["Metropolitan Transportation Authority", "MTA Police", "Long Island Rail Road", "NYC Transit", "AirTrain"], ["MTA", "LIRR"]),
    ("Public Service Commission / DPS", ["Department of Public Service", "Public Service Commission"], ["DPS", "PSC"]),
    ("OTDA", ["Office of Temporary and Disability Assistance", "Office for Temporary and Disability Assistance"], ["OTDA"]),
    ("OASAS", ["Office of Addiction Services and Supports"], ["OASAS"]),
    ("NYS Office for the Aging", ["Office for the Aging"], ["NYSOFA", "SOFA"]),
    ("New York State Police", ["State Police"], ["NYSP"]),
    ("NYSERDA", ["Energy Research and Development Authority"], ["NYSERDA"]),
    ("NYPA", ["New York Power Authority", "Power Authority"], ["NYPA"]),
    ("Office of Parks, Recreation and Historic Preservation", ["Office of Parks, Recreation and Historic Preservation", "State Parks"], ["OPRHP"]),
    ("Department of State", ["Department of State"], ["DOS"]),
    ("Office of Information Technology Services", ["Office of Information Technology Services"], ["ITS"]),
    ("Office of General Services", ["Office of General Services"], ["OGS"]),
    ("Office for People With Developmental Disabilities", ["Office for People With Developmental Disabilities"], ["OPWDD"]),
    ("Division of Homeland Security and Emergency Services", ["Division of Homeland Security and Emergency Services"], ["DHSES"]),
    ("Department of Veterans' Services", ["Department of Veterans' Services", "Division of Veterans' Services", "Department of Veterans’ Services", "Division of Veterans’ Services"], ["DVS"]),
    ("DMV", ["Department of Motor Vehicles"], ["DMV"]),
    ("Department of Civil Service", ["Department of Civil Service"], ["DCS"]),
    ("Office for the Prevention of Domestic Violence", ["Office for the Prevention of Domestic Violence"], ["OPDV"]),
    ("Division of Human Rights", ["Division of Human Rights"], ["DHR"]),
    ("Office of Victim Services", ["Office of Victim Services"], ["OVS"]),
    ("DASNY", ["Dormitory Authority"], ["DASNY"]),
    ("Office of Cannabis Management", ["Office of Cannabis Management"], ["OCM"]),
    ("State Liquor Authority", ["State Liquor Authority"], ["SLA"]),
    ("Workers' Compensation Board", ["Workers' Compensation Board", "Workers’ Compensation Board"], ["WCB"]),
    ("Thruway Authority", ["Thruway Authority"], []),
    ("Port Authority of New York and New Jersey", ["Port Authority"], ["PANYNJ"]),
    ("Canal Corporation", ["Canal Corporation"], []),
    ("Office for New Americans", ["Office for New Americans"], ["ONA"]),
    ("Environmental Facilities Corporation", ["Environmental Facilities Corporation"], ["EFC"]),
    ("State Board of Elections", ["Board of Elections"], []),
    ("New York State Council on the Arts", ["Council on the Arts"], ["NYSCA"]),
    ("Division of the Budget", ["Division of the Budget"], []),
    ("SUNY", ["State University of New York"], ["SUNY"]),
    ("CUNY", ["City University of New York"], ["CUNY"]),
]

# Which agency a subject ordinarily belongs to, by words in the proposal's TITLE. Used only when the proposal names
# no agency. General knowledge of State agency jurisdictions; first match wins, so specific subjects come first.
TOPIC_AGENCY_RULES = [
    ("Workers' Compensation Board", ["workers' compensation", "workers’ compensation"]),
    ("OCFS", ["child care", "childcare", "foster care", "child welfare", "runaway", "adoptive", "adoption"]),
    ("OASAS", ["opioid", "overdose", "addiction", "substance use", "naloxone", "buprenorphine"]),
    ("Office for People With Developmental Disabilities", ["developmental disabilit*"]),
    ("OMH", ["mental health", "mental illness", "psychiatric", "suicide", "behavioral health"]),
    ("Department of Veterans' Services", ["veteran", "gold star"]),
    ("Office for the Prevention of Domestic Violence", ["domestic violence", "gender-based violence", "sexual assault"]),
    ("Division of Human Rights", ["discrimination", "human rights", "hate and bias"]),
    ("Office for New Americans", ["immigrant", "new americans", "refugee"]),
    ("NYS Office for the Aging", ["aging", "older adults", "older new yorkers", "seniors"]),
    ("State Board of Elections", ["voting", "voter", "polling", "elections", "ballot"]),
    ("State Liquor Authority", ["alcohol", "liquor", "to-go drinks"]),
    ("Office of Cannabis Management", ["cannabis"]),
    ("Public Service Commission / DPS", ["utility", "utilities", "ratepayer", "energy affordability", "energy service companies"]),
    ("HCR", ["mitchell-lama", "land bank"]),
    ("DFS", ["insurance", "insurer", "banking", "overdraft", "buy now, pay later", "buy now pay later", "pharmacy benefit", "medical debt", "student loan"]),
    ("Department of State", ["consumer", "subscription", "refund", "llc", "cosmetology", "code official", "condominium", "filing requirements", "downtown revitalization", "ny forward", "new york forward", "attendance list"]),
    ("Office of General Services", ["procurement", "state office building", "state fleet", "state assets"]),
    ("Department of Civil Service", ["civil service", "public sector workforce", "state workforce", "public servants", "paid parental leave"]),
    ("Office of Information Technology Services", ["digital", "e-signature", "one id", "cyber", "design system", "customer experience", "call wait"]),
    ("OTDA", ["snap", "public assistance", "homeless", "shelter", "summer ebt", "food benefits", "benefits participation"]),
    ("DOH", ["wic", "maternal", "birth", "doula", "lactation", "medicaid", "hospital", "nursing home", "abortion", "reproductive", "contraception", "healthcare", "health care", "public health", "medical", "essential plan", "emergency medical services"]),
    ("DOCCS", ["parole", "incarcerat*", "prison", "correctional", "re-entry", "reentry"]),
    ("New York State Police", ["state police"]),
    ("DMV", ["dmv", "driver", "license plate", "dwi", "drugged driving", "motorcycle"]),
    ("MTA", ["subway", "mta", "metro-north", "lirr", "penn station", "congestion pricing", "interborough", "second avenue", "transit"]),
    ("DOT", ["highway", "bridge", "roads", "route 17", "interchange", "expressway", "skyway", "airport", "speed limit", "work zone", "crash", "bike lane", "pedestrian"]),
    ("Division of Homeland Security and Emergency Services", ["emergency response", "disaster", "first responder", "fire service", "firefighter", "volunteer fire"]),
    ("DCJS", ["gun", "violence", "crime", "prosecutor", "discovery", "bail", "law enforcement", "retail theft", "public safety", "victim"]),
    ("Agriculture & Markets", ["farm", "farming", "farmer", "agricultur*", "agribusiness", "dairy", "maple", "food supply", "nourish new york", "state fair", "hemp"]),
    ("Office of Parks, Recreation and Historic Preservation", ["state park", "parks", "swim*", "pool", "trail", "playground"]),
    ("NYSERDA", ["offshore wind", "solar", "energy storage", "clean energy", "heat pump", "ev charging", "electrif*", "hydrogen", "renewable", "weatheriz*", "emissions", "nuclear"]),
    ("DEC", ["clean water", "water quality", "wetland", "flood", "waste", "recycling", "pfas", "air quality", "forest", "environmental", "lake", "trees", "conservation"]),
    ("HCR", ["housing", "tenant", "rent", "homeowner", "homebuyer", "homes", "mitchell-lama"]),
    ("Department of Taxation and Finance", ["tax credit", "tax cut", "tax relief", "taxes", "rebate", "inflation refund"]),
    ("Higher Education Services Corporation", ["tuition assistance", "financial aid", "loan forgiveness"]),
    ("SED", ["school", "student", "teacher", "literacy", "reading", "pre-k", "prekindergarten", "tutoring", "college"]),
    ("DOL", ["minimum wage", "wage", "workers", "apprenticeship", "unemployment", "workforce", "paid leave", "labor"]),
    ("New York State Council on the Arts", ["arts"]),
    ("Empire State Development", ["small business", "semiconductor", "startup", "economic development", "mwbe", "innovation", "manufactur*", "tourism", "businesses"]),
]


def agency_from_topic(title):
    """Whole words only (a plural is allowed), so "transit" does not fire on "transitional" or "labor" on
    "laboratory". A needle ending in * matches as a prefix ("incarcerat*")."""
    lowered = normalize_whitespace(title).lower().replace("\u2019", "'")
    for agency, needles in TOPIC_AGENCY_RULES:
        for needle in needles:
            needle = needle.replace("\u2019", "'")
            if needle.endswith("*"):
                pattern = r"(?<![a-z])" + re.escape(needle[:-1])
            else:
                pattern = r"(?<![a-z])" + re.escape(needle) + r"(?:s|es)?(?![a-z])"
            if re.search(pattern, lowered):
                return agency, needle.rstrip("*")
    return "", ""


AGENCY_INFERENCE_ORDER = "topic_first"  # "chapter_first" scored lower against known leads (12/2/26)

NON_AGENCY_GUESSES = {"New York City", "Local law enforcement", "State ethics bodies"}


def agencies_named_in(text):
    """Agencies the text names outright: {canonical name: (position of first mention, number of mentions)}."""
    text = (text or "").replace("\u2019", "'")
    found = {}
    for canonical, full_names, abbreviations in AGENCY_NAMES:
        positions = []
        for name in full_names:
            pattern = re.escape(name.replace("\u2019", "'")).replace(r"\ ", r"\s+")
            positions.extend(match.start() for match in re.finditer(pattern, text, flags=re.IGNORECASE))
        for abbreviation in abbreviations:
            positions.extend(match.start() for match in re.finditer(r"(?<![A-Za-z0-9])" + re.escape(abbreviation) + r"(?![A-Za-z0-9])", text))
        if positions:
            found[canonical] = (min(positions), len(positions))
    return found


def infer_agencies_with_text(row):
    """Assign lead and supporting agencies and record how the lead was arrived at.

    lead_agency_basis:
      named     the proposal's own title or text names the agency. Lead = the one named in the title, else the one
                named most often (first-named breaks ties); any others named become supporting agencies.
      inferred  no agency is named anywhere in the proposal. The lead is a guess from the chapter it sits in and
                keywords in its title (the generators' infer_agencies rules). Treat as a guess.
      (blank)   nothing named and no guess available.
    MANUAL_ROW_OVERRIDES later marks hand-assigned leads as "assigned".
    """
    title = normalize_whitespace(row["proposal_title"])
    body = row.get("commitment_text", "") or ""
    in_title = agencies_named_in(title)
    in_text = agencies_named_in(f"{title}\n{body}")

    lead = []
    support = []
    basis = ""
    detail = ""
    if in_text:
        if in_title:
            lead_name = min(in_title, key=lambda name: in_title[name][0])
        else:
            lead_name = min(in_text, key=lambda name: (-in_text[name][1], in_text[name][0]))
        lead = [lead_name]
        support = [name for name in sorted(in_text, key=lambda name: in_text[name][0]) if name != lead_name]
        basis = "named"
        detail = "named in the title" if in_title else "named in the proposal text"
    else:
        # A chapter guess of "Executive Chamber / cross-agency" is a shrug, not an agency; such items stay unidentified.
        guess_lead = [name for name in split_agencies(row.get("lead_agency_section_guess", "")) if name not in NON_AGENCY_GUESSES and not name.startswith("Executive Chamber")]
        guess_support = [name for name in split_agencies(row.get("supporting_agencies_section_guess", "")) if name not in NON_AGENCY_GUESSES]
        topic_agency, topic_word = agency_from_topic(title)
        chapter = normalize_whitespace(row.get("subsection") or row.get("section_bucket") or "")
        if AGENCY_INFERENCE_ORDER == "topic_first" and topic_agency:
            lead, basis, detail = [topic_agency], "inferred", f'subject of the title ("{topic_word}")'
        elif guess_lead:
            lead = [standardize_agencies(guess_lead[0])]
            support = [standardize_agencies(name) for name in guess_lead[1:] + guess_support]
            basis, detail = "inferred", f"chapter ({chapter})"
        elif topic_agency:
            lead, basis, detail = [topic_agency], "inferred", f'subject of the title ("{topic_word}")'

    row["lead_agency"] = "; ".join(lead)
    row["supporting_agencies"] = "; ".join(support)
    row["lead_agency_standardized"] = standardize_agencies(row["lead_agency"])
    row["supporting_agencies_standardized"] = standardize_agencies(row["supporting_agencies"])
    row["lead_agency_basis"] = basis
    row["lead_agency_basis_detail"] = detail
    row["agencies_named_in_text"] = "; ".join(sorted(in_text, key=lambda name: in_text[name][0]))
    return row


def split_agencies(value):
    return [normalize_whitespace(part) for part in (value or "").split(";") if normalize_whitespace(part)]


def contains_phrase(text, needle):
    pattern = r"(?<![a-z0-9])" + re.escape(needle).replace(r"\ ", r"\s+") + r"(?![a-z0-9])"
    return re.search(pattern, text) is not None


def infer_status_evidence(row):
    title = row["proposal_title"].lower()
    item_type = row["item_type_clean"]
    binary = row["binary_evaluable"]
    if binary == "yes":
        if item_type == "legislation/regulation":
            return "statute, enacted bill, or chapter law"
        if row["implementation_pathway_clean"] == "executive_budget":
            return "budget appropriation or program line"
        return "executive order, agency launch, or official announcement"
    if any(token in title for token in ["funding", "grant", "investment", "tax credit", "reimbursement"]):
        return "budget appropriation, program awards, or fiscal documents"
    if any(token in title for token in ["expand", "improve", "increase", "reduce", "support", "strengthen"]):
        return "implementation metrics, agency reports, or budget plus rollout evidence"
    return "agency report or official implementation evidence"


def tokenize(title):
    words = re.findall(r"[a-z0-9]+", title.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def choose_best_match(current_row, prior_rows):
    theme = current_row["overlap_theme"]
    related_themes = {
        "aging_long_term_care": {"aging_long_term_care", "aging_master_plan"},
        "office_conversion": {"office_conversion", "housing_general"},
        "housing_planning_governance": {"housing_planning_governance", "housing_general"},
        "mental_health_supportive_housing": {"mental_health_supportive_housing", "housing_supply"},
    }
    candidates = [
        r for r in prior_rows if r["overlap_theme"] in related_themes.get(theme, {theme})
    ]
    if not candidates:
        section_pairs = {
            "Housing / homelessness": {"Housing / homelessness", "Communities / infrastructure / economic development"},
            "Mental health": {"Mental health", "Health care"},
            "Public safety / justice": {"Public safety / justice", "Public safety / gun violence", "People / workforce / reentry / food systems"},
            "Health care": {"Health care"},
            "Climate / energy / environment": {"Climate / energy / environment"},
            "Labor / affordability": {"People / workforce / reentry / food systems"},
            "Schools / higher education": {"Schools / higher education"},
            "Economic development / business": {"Communities / infrastructure / economic development", "People / workforce / reentry / food systems"},
            "Agriculture / food systems": {"People / workforce / reentry / food systems"},
            "Equity / inclusion / social policy": {"Equity / inclusion / veterans / immigrants", "Health care", "Housing / homelessness"},
            "Government / democracy": {"Government reform", "People / workforce / reentry / food systems"},
            "Child care": {"People / workforce / reentry / food systems", "Schools / higher education"},
            "Government workforce / operations": {"Government reform", "People / workforce / reentry / food systems"},
            "Transportation / infrastructure": {"Communities / infrastructure / economic development", "Climate / energy / environment"},
            "Government operations / customer experience": {"Government reform", "People / workforce / reentry / food systems"},
            "Communities / infrastructure": {"Communities / infrastructure / economic development", "Transportation / infrastructure", "Housing / homelessness"},
            "Parks / recreation": {"Communities / infrastructure / economic development", "Climate / energy / environment"},
        }
        candidates = [
            r for r in prior_rows if r["section_bucket"] in section_pairs.get(current_row["section_bucket"], set())
        ]

    title_tokens = tokenize(current_row["proposal_title"])
    best = None
    best_score = 0.0
    for candidate in candidates:
        candidate_tokens = tokenize(candidate["proposal_title"])
        if not candidate_tokens:
            continue
        score = len(title_tokens & candidate_tokens) / len(title_tokens | candidate_tokens)
        if candidate["overlap_theme"] == theme:
            score += 0.35
        # A shared lead agency counts only when both proposals name it. An inferred lead comes from the chapter or
        # subject, which the theme already captures, so it is not separate evidence that two items are the same.
        both_stated = (
            current_row.get("lead_agency_basis") in {"named", "assigned"}
            and candidate.get("lead_agency_basis") in {"named", "assigned"}
        )
        if both_stated and current_row["lead_agency_standardized"] and current_row["lead_agency_standardized"] == candidate["lead_agency_standardized"]:
            score += 0.15
        if score > best_score:
            best = candidate
            best_score = score

    shared = tokenize(best["proposal_title"]) & title_tokens if best else set()
    exact_or_related = best and best["overlap_theme"] in related_themes.get(theme, {theme})
    if best_score < 0.45 and not (exact_or_related and shared and best_score >= 0.35):
        return None, "", ""
    if not shared:
        # same theme and agency but no title word in common is not a continuation
        return None, "", ""

    relation = "continuation"
    lowered = current_row["proposal_title"].lower()
    if any(token in lowered for token in ["double ", "triple ", "increase ", "expand ", "provide $", "250 million"]):
        relation = "expansion"
    elif any(token in lowered for token in ["ensure access", "improve ", "modernize ", "secure the mta", "move forward"]):
        relation = "follow_on"

    basis = f"theme={theme}; shared_terms={', '.join(sorted(tokenize(best['proposal_title']) & title_tokens)[:6])}"
    return best, relation, basis


def enrich_rows(rows, year):
    enriched = []
    for index, row in enumerate(rows, start=1):
        out = dict(row)
        out["commitment_id"] = f"{year}{index:03d}"
        out["proposal_title"] = normalize_whitespace(out["proposal_title"])
        # The generators' guess from chapter and title keywords. Kept in its own columns so the text pass
        # (infer_agencies_with_text, run after body text is attached) can fall back on it and say so.
        out["lead_agency_section_guess"] = out["lead_agency"]
        out["supporting_agencies_section_guess"] = out["supporting_agencies"]
        out["lead_agency_basis"] = "inferred" if out["lead_agency"] else ""
        out["lead_agency_basis_detail"] = ""
        out["agencies_named_in_text"] = ""
        out["lead_agency_standardized"] = standardize_agencies(out["lead_agency"])
        out["supporting_agencies_standardized"] = standardize_agencies(out["supporting_agencies"])
        out["item_type_clean"] = infer_item_type(out)
        out["implementation_pathway_clean"] = infer_pathway(out)
        out["binary_evaluable"], out["binary_unit"] = infer_binary(out["proposal_title"])
        out["overlap_theme"] = infer_theme(out)
        out["status_evidence_needed"] = infer_status_evidence(out)
        out["source_quality"] = "cleaned_toc_pass" if year == "2023" else "first_pass_toc"
        out["continuity_to_prior_year"] = ""
        out["matched_prior_commitment_id"] = ""
        out["matched_prior_title"] = ""
        out["match_basis"] = ""
        override = MANUAL_ROW_OVERRIDES.get(out["proposal_title"])
        if override:
            if "lead_agency" in override:
                out["lead_agency"] = override["lead_agency"]
                out["lead_agency_standardized"] = standardize_agencies(out["lead_agency"])
                out["lead_agency_basis"] = "assigned"
                out["lead_agency_basis_detail"] = "assigned by hand"
            if "supporting_agencies" in override:
                out["supporting_agencies"] = override["supporting_agencies"]
                out["supporting_agencies_standardized"] = standardize_agencies(out["supporting_agencies"])
            if "overlap_theme" in override:
                out["overlap_theme"] = override["overlap_theme"]
        enriched.append(out)
    return enriched


def write_csv(path, rows):
    fieldnames = list(rows[0].keys())
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def write_crosswalk(path, rows):
    fieldnames = [
        "commitment_id",
        "proposal_title",
        "overlap_theme",
        "continuity_to_prior_year",
        "matched_prior_commitment_id",
        "matched_prior_title",
        "match_basis",
    ]
    with path.open("w", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "commitment_id": row["commitment_id"],
                    "proposal_title": row["proposal_title"],
                    "overlap_theme": row["overlap_theme"],
                    "continuity_to_prior_year": row["continuity_to_prior_year"],
                    "matched_prior_commitment_id": row["matched_prior_commitment_id"],
                    "matched_prior_title": row["matched_prior_title"],
                    "match_basis": row["match_basis"],
                }
            )


def write_memo(path, dropped_by_year, enriched_by_year):
    lines = [
        "Analysis update",
        "",
        "Outputs created:",
    ]
    for year in sorted(OUTPUT_FILES):
        lines.append(f"- {OUTPUT_FILES[year].name}")
    for year in ["2023", "2024", "2025", "2026"]:
        lines.append(f"- {year}-crosswalk.csv")
    lines.extend(["", "Year summaries:"])
    for year in sorted(enriched_by_year):
        rows = enriched_by_year[year]
        raw_count = len(read_csv(INPUT_FILES[year]))
        lines.append(f"- {year}: {raw_count} raw rows, {len(dropped_by_year[year])} dropped, {len(rows)} kept")
    lines.extend(
        [
            "",
            "Important caution:",
            "- 2024-2026 imports are first-pass TOC extractions and still include some subgroup noise.",
            "- Continuity links beyond 2023 are structured first passes and will need manual review.",
        ]
    )

    path.write_text("\n".join(lines) + "\n")


def main():
    dropped_by_year = defaultdict(list)
    cleaned_rows = {}
    enriched_by_year = {}
    title_maps = {}

    for year, path in INPUT_FILES.items():
        raw_rows = read_csv(path)
        if year == "2022":
            cleaned, dropped = clean_2022_rows(raw_rows)
        elif year == "2023":
            cleaned, dropped = clean_2023_rows(raw_rows)
        elif year in {"2024", "2025", "2026"}:
            cleaned, dropped = clean_later_year_rows(raw_rows, year)
        else:
            cleaned, dropped = raw_rows, []
        cleaned_rows[year] = cleaned
        dropped_by_year[year] = dropped
        enriched_by_year[year] = enrich_rows(cleaned, year)
        title_maps[year] = {row["proposal_title"]: row for row in enriched_by_year[year]}

    ordered_years = sorted(enriched_by_year)
    for year in ordered_years[1:]:
        prior_year = str(int(year) - 1)
        if prior_year not in enriched_by_year:
            continue
        for row in enriched_by_year[year]:
            manual = MANUAL_MATCHES.get(row["proposal_title"])
            if manual:
                match = title_maps[prior_year].get(manual["prior_title"])
                if match:
                    row["continuity_to_prior_year"] = manual["relation"]
                    row["matched_prior_commitment_id"] = match["commitment_id"]
                    row["matched_prior_title"] = match["proposal_title"]
                    row["match_basis"] = manual["basis"]
                    continue
            match, relation, basis = choose_best_match(row, enriched_by_year[prior_year])
            if match is None:
                row["continuity_to_prior_year"] = "new"
                continue
            row["continuity_to_prior_year"] = relation
            row["matched_prior_commitment_id"] = match["commitment_id"]
            row["matched_prior_title"] = match["proposal_title"]
            row["match_basis"] = basis

    for year, rows in enriched_by_year.items():
        write_csv(OUTPUT_FILES[year], rows)
    for year in ordered_years[1:]:
        crosswalk_path = ROOT / f"{int(year)-1}-{year}-crosswalk.csv"
        write_crosswalk(crosswalk_path, enriched_by_year[year])
    write_memo(OUTPUT_MEMO, dropped_by_year, enriched_by_year)

    print("Wrote enriched inventories and pairwise crosswalks for 2022-2026")


if __name__ == "__main__":
    main()
