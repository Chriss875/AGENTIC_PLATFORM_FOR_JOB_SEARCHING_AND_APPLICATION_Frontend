"""Suggestion lists for the preference dropdowns. Anything a user types that is
not in these lists is saved to custom_options so we can review and promote it."""

OPTIONS = {
    "areas": [
        "Accounting, Audit & Tax", "Banking & Financial Services", "Insurance",
        "Sales & Business Development", "Marketing, Advertising & PR",
        "Customer Service & Call Centre", "Administration & Office Support",
        "Human Resources & Recruitment", "Procurement & Supply Chain",
        "Logistics, Warehousing & Transport", "Driving & Operators",
        "Project & Programme Management", "General Management & Executive",
        "Information Technology & Software", "Data, Research & M&E",
        "Engineering (Civil, Electrical, Mechanical)", "Technical & Skilled Trades",
        "Construction & Real Estate", "Mining, Oil, Gas & Energy",
        "Manufacturing & Production", "Agriculture, Livestock & Environment",
        "Healthcare & Nursing", "Pharmacy & Laboratory", "Education, Teaching & Training",
        "Hospitality, Tourism & Food", "Legal & Compliance",
        "NGO, Development & Humanitarian", "Social Work & Community Development",
        "Media, Design & Creative", "Security & Safety (HSE)", "Consultancy & Advisory",
        "Public Administration & Governance", "Retail & Merchandising",
    ],
    "industries": [
        "Banking & Finance", "Insurance", "Telecommunications", "Healthcare", "Education",
        "Mining", "Oil, Gas & Energy", "Manufacturing & FMCG", "Agriculture & Agribusiness",
        "Construction & Real Estate", "Hospitality & Tourism", "Logistics & Transport",
        "Retail & Wholesale", "ICT & Technology", "Government & Public Sector",
        "NGO / Development", "Media & Advertising", "Legal & Professional Services",
        "Automotive", "Security Services",
    ],
    "locations": [
        "Anywhere in Tanzania", "Dar es Salaam", "Arusha", "Dodoma", "Mwanza", "Mbeya", "Morogoro",
        "Kilimanjaro", "Tanga", "Pwani (Coast)", "Geita", "Shinyanga", "Mara", "Kagera", "Kigoma",
        "Tabora", "Singida", "Iringa", "Njombe", "Ruvuma", "Mtwara", "Lindi", "Rukwa", "Katavi",
        "Songwe", "Simiyu", "Manyara", "Mjini Magharibi (Zanzibar)", "Unguja North (Zanzibar)",
        "Unguja South (Zanzibar)", "Pemba North (Zanzibar)", "Pemba South (Zanzibar)",
        "East Africa (Kenya, Uganda, Rwanda)", "International",
    ],
}


# Role titles grouped by the function (area) they belong to. Built from the most
# common core roles in scraped Tanzanian postings, plus common global roles.
ROLE_TITLES_BY_AREA = {
    "Accounting, Audit & Tax": ["Accountant", "Assistant Accountant", "Senior Accountant", "Financial Controller", "Finance Manager", "Finance Officer", "Internal Auditor", "IT Auditor", "Payroll Administrator", "Tax Officer", "Cashier"],
    "Banking & Financial Services": ["Relationship Manager", "Relationship Officer", "Branch Manager", "Credit Officer", "Bank Teller", "Customer Service Officer", "Compliance Officer", "Operational Risk Manager", "Bancassurance Officer", "Direct Sales Agent"],
    "Insurance": ["Insurance Agent", "Underwriter", "Claims Officer", "Bancassurance Officer", "Direct Sales Agent"],
    "Sales & Business Development": ["Sales Executive", "Sales Representative", "Sales Supervisor", "Territory Manager", "Route Sales Supervisor", "Sales Manager", "Business Development Manager", "Medical Representative", "Key Account Manager", "Customer Success Manager"],
    "Marketing, Advertising & PR": ["Marketing Officer", "Marketing Manager", "Brand Manager", "Merchandiser", "Digital Marketing Officer", "Communications Officer", "Product Manager"],
    "Customer Service & Call Centre": ["Customer Service Officer", "Call Centre Agent", "Customer Care Representative", "Customer Success Manager"],
    "Administration & Office Support": ["Administrative Assistant", "Administration Officer", "Personal Secretary", "Receptionist", "Data Entry Operator", "Records Officer", "Office Manager"],
    "Human Resources & Recruitment": ["Human Resources Officer", "HR Manager", "Recruitment Officer", "Payroll Administrator", "Training Officer"],
    "Procurement & Supply Chain": ["Procurement Officer", "Supply Chain Officer", "Store Keeper", "Store Supervisor", "Inventory Controller", "Procurement Manager"],
    "Logistics, Warehousing & Transport": ["Logistics Officer", "Transport Officer", "Warehouse Manager", "Warehouse Supervisor", "Store Keeper", "Clearing & Forwarding Officer", "Fleet Manager"],
    "Driving & Operators": ["Driver", "Forklift Operator", "Excavator Operator", "Wheel Loader Operator", "Grader Operator", "Machine Operator"],
    "Project & Programme Management": ["Project Manager", "Project Coordinator", "Programme Coordinator", "Project Assistant", "Programme Manager"],
    "General Management & Executive": ["Operations Manager", "General Manager", "Chief Executive Officer", "Team Leader", "Superintendent", "Branch Manager"],
    "Information Technology & Software": ["ICT Officer", "IT Support Officer", "IT Analyst", "Software Developer", "Full Stack Developer", "Frontend Developer", "Backend Developer", "Systems Administrator", "Network Engineer", "Application Support Engineer", "Data Analyst", "Data Scientist", "Business Analyst", "Product Designer", "UX Designer", "Cybersecurity Analyst"],
    "Data, Research & M&E": ["Data Analyst", "Data Scientist", "Research Officer", "Monitoring & Evaluation Officer", "Statistician", "Business Analyst", "Data Entry Operator"],
    "Engineering (Civil, Electrical, Mechanical)": ["Civil Engineer", "Electrical Engineer", "Mechanical Engineer", "Site Engineer", "Maintenance Manager", "Quantity Surveyor", "Biomedical Engineer"],
    "Technical & Skilled Trades": ["Technician", "Artisan", "Electrician", "Auto Electrician", "Mechanic", "Instrumentation Technician", "Foreman", "Welder", "Plumber", "Carpenter"],
    "Construction & Real Estate": ["Site Engineer", "Quantity Surveyor", "Architect", "Foreman", "Property Manager", "Real Estate Agent"],
    "Mining, Oil, Gas & Energy": ["Mining Engineer", "Geologist", "Plant Supervisor", "Underground Mining Manager", "Mine Surveyor", "Driller", "Solar Technician"],
    "Manufacturing & Production": ["Plant Supervisor", "Production Supervisor", "Line Supervisor", "Machine Operator", "Quality Control Officer", "Factory Engineer", "Maintenance Manager"],
    "Agriculture, Livestock & Environment": ["Farm Manager", "Farm Supervisor", "Agronomist", "Veterinary Officer", "Environmental Officer"],
    "Healthcare & Nursing": ["Registered Nurse", "Enrolled Nurse", "Assistant Nursing Officer", "Clinical Officer", "Medical Officer", "Paediatrician", "Gynaecologist", "Physiotherapist", "Radiographer", "Optometry Technician", "Counsellor"],
    "Pharmacy & Laboratory": ["Pharmacist", "Pharmaceutical Technician", "Laboratory Technician", "Laboratory Technologist", "Lab Chemist"],
    "Education, Teaching & Training": ["Teacher", "Mathematics Teacher", "Science Teacher", "ICT Teacher", "Primary School Teacher", "Tutorial Assistant", "Assistant Lecturer", "Lecturer", "Trainer"],
    "Hospitality, Tourism & Food": ["Chef", "Sous Chef", "Waiter", "Housekeeper", "Hotel Manager", "Barman", "Camp Manager", "Receptionist", "Tour Guide"],
    "Legal & Compliance": ["Legal Officer", "Corporate Counsel", "Compliance Officer", "Company Secretary"],
    "NGO, Development & Humanitarian": ["Programme Officer", "Programme Analyst", "Monitoring & Evaluation Officer", "Community Development Officer", "Project Assistant", "Research Officer", "Grants Officer"],
    "Social Work & Community Development": ["Community Development Officer", "Social Worker", "Counsellor", "Programme Officer"],
    "Media, Design & Creative": ["Graphic Designer", "Content Developer", "Communications Officer", "Video Editor", "Journalist", "Product Designer", "UX Designer"],
    "Security & Safety (HSE)": ["Health & Safety Officer", "HSE Officer", "Security Officer", "Security Supervisor"],
    "Consultancy & Advisory": ["Consultant", "Business Analyst", "Research Officer"],
    "Public Administration & Governance": ["Administrative Assistant", "Records Officer", "Planning Officer", "Policy Officer", "Legal Officer"],
    "Retail & Merchandising": ["Merchandiser", "Shop Attendant", "Store Manager", "Cashier", "Sales Representative"],
}

# Swahili search aliases: typing one of these suggests the English title.
ROLE_TITLE_ALIASES = {
    "Accountant": ["mhasibu"], "Internal Auditor": ["mkaguzi", "mkaguzi wa ndani"],
    "Teacher": ["mwalimu"], "Lecturer": ["mhadhiri"], "Tutorial Assistant": ["mkufunzi msaidizi"],
    "Registered Nurse": ["muuguzi", "nesi"], "Medical Officer": ["daktari", "afisa tabibu"],
    "Clinical Officer": ["afisa tabibu"], "Pharmacist": ["mfamasia"],
    "Laboratory Technician": ["mtaalamu wa maabara", "fundi maabara"],
    "Driver": ["dereva"], "Personal Secretary": ["katibu", "katibu muhtasi"],
    "Receptionist": ["mpokezi"], "Administrative Assistant": ["karani", "msaidizi wa ofisi"],
    "Procurement Officer": ["afisa manunuzi", "afisa ununuzi"],
    "Human Resources Officer": ["afisa rasilimali watu", "afisa utumishi"],
    "Store Keeper": ["mtunza stoo", "mtunza ghala"], "Chef": ["mpishi"], "Waiter": ["mhudumu"],
    "Credit Officer": ["afisa mikopo"], "Cashier": ["mtunza fedha", "karani wa fedha"],
    "Security Officer": ["mlinzi", "afisa usalama"], "Legal Officer": ["mwanasheria", "wakili"],
    "ICT Officer": ["afisa tehama"], "Sales Executive": ["afisa mauzo"], "Marketing Officer": ["afisa masoko"],
    "Project Manager": ["meneja mradi"], "Veterinary Officer": ["daktari wa mifugo", "afisa mifugo"],
    "Monitoring & Evaluation Officer": ["afisa ufuatiliaji na tathmini"],
    "Community Development Officer": ["afisa maendeleo ya jamii"],
    "Technician": ["fundi"], "Electrician": ["fundi umeme"], "Mechanic": ["fundi magari"],
    "Civil Engineer": ["mhandisi", "mhandisi wa ujenzi"], "Electrical Engineer": ["mhandisi wa umeme"],
    "Mechanical Engineer": ["mhandisi wa mitambo"], "Agronomist": ["afisa kilimo"],
    "Farm Manager": ["meneja wa shamba"], "Social Worker": ["afisa ustawi wa jamii"],
}

OPTIONS["roleTitles"] = sorted({t for titles in ROLE_TITLES_BY_AREA.values() for t in titles})
OPTIONS["roleTitlesByArea"] = ROLE_TITLES_BY_AREA
OPTIONS["roleTitleAliases"] = ROLE_TITLE_ALIASES


def _c(*pairs):
    return [{"value": v, "label": l} for v, l in pairs]


# Fixed choices for checkboxes, radios and selects. Single choices store "value".
CHOICES = {
    "employerTypes": [
        "Private company (local business, SME, corporate or multinational)",
        "Government and public institutions (ministries, councils, parastatals, public universities)",
        "NGO and non-profit (local and international)",
        "UN, embassies and regional bodies (UN agencies, donors, EAC, African Union)",
    ],
    "dealbreakers": [
        "Commission-only pay", "Requires own vehicle", "Night shifts",
        "Requires relocation", "Heavy travel (over 50%)",
    ],
    "agencyPolicy": _c(("include", "Include them"), ("include_notify", "Include, but tell me"),
                       ("exclude", "Exclude them")),
    "relocation": _c(("no", "No, I will stay where I am"), ("region", "Within my region"),
                     ("tanzania", "Anywhere in Tanzania"), ("east_africa", "East Africa"),
                     ("anywhere", "Anywhere")),
    "applyMode": _c(("notify_only", "Only notify me"),
                    ("ask_whatsapp", "Send me a WhatsApp message with an Apply button"),
                    ("auto_strong", "Apply automatically to strong matches, tell me after")),
    "alertTiming": _c(("instant", "Instantly"), ("morning", "Morning digest (07:00)"),
                      ("evening", "Evening digest (18:00)")),
    "language": _c(("sw", "Kiswahili"), ("en", "English")),
    "minMatch": [60, 70, 80, 90],
    "weeklyCap": [5, 10, 20, 0],  # 0 means no limit
    "salary": {
        "TZS": [0, 300000, 500000, 1000000, 2000000, 3500000, 5000000, 8000000],
        "USD": [0, 300, 500, 1000, 2000, 3500, 5000, 8000],
    },
}
OPTIONS["choices"] = CHOICES


# Well-known employers in Tanzania, grouped by sector. This is a starting list:
# users can type any company that is missing, and those entries are recorded in
# custom_options so we can review and add the common ones.
COMPANIES_BY_SECTOR = {
    "Banks & finance": [
        "CRDB Bank", "NMB Bank", "NBC Bank", "Stanbic Bank Tanzania", "Standard Chartered Tanzania",
        "Absa Bank Tanzania", "Equity Bank Tanzania", "KCB Bank Tanzania", "I&M Bank Tanzania",
        "Exim Bank Tanzania", "DCB Commercial Bank", "Azania Bank", "Akiba Commercial Bank",
        "Mwalimu Commercial Bank", "Mkombozi Commercial Bank", "Citibank Tanzania",
        "Diamond Trust Bank (DTB)", "NCBA Bank Tanzania", "Bank of Africa Tanzania",
        "Access Bank Tanzania", "Habib African Bank", "Amana Bank", "China Dasheng Bank",
        "Maendeleo Bank", "Tanzania Postal Bank (TPB)", "Tanzania Commercial Bank (TCB)",
        "Tanzania Agricultural Development Bank (TADB)", "Tanzania Investment Bank",
        "Bank of Tanzania", "Letshego Tanzania", "FINCA Tanzania", "VisionFund Tanzania",
        "BRAC Tanzania Finance", "PRIDE Tanzania", "Selcom",
    ],
    "Insurance & pensions": [
        "NIC Insurance", "Jubilee Insurance", "Sanlam Tanzania", "Britam Tanzania",
        "Alliance Insurance", "Strategis Insurance", "Heritage Insurance", "Old Mutual Tanzania",
        "Milembe Insurance", "National Health Insurance Fund (NHIF)",
        "National Social Security Fund (NSSF)", "PSSSF", "Workers Compensation Fund (WCF)",
    ],
    "Telecom & media": [
        "Vodacom Tanzania", "Airtel Tanzania", "Yas Tanzania", "Halotel", "TTCL",
        "Zantel", "Azam Media", "StarTimes Tanzania", "MultiChoice Tanzania (DStv)",
        "Mwananchi Communications (MCL)", "IPP Media", "Clouds Media Group",
        "Tanzania Broadcasting Corporation (TBC)", "Global Publishers",
    ],
    "Mining": [
        "Barrick (North Mara & Bulyanhulu)", "AngloGold Ashanti (Geita Gold Mine)",
        "Perseus Mining Tanzania", "Shanta Gold", "Buckreef Gold", "Williamson Diamonds",
        "TanzaniteOne", "Twiga Minerals", "Lifezone Metals (Kabanga Nickel)", "STAMICO",
        "Fema Mining & Drilling", "Geological Survey of Tanzania (GST)",
    ],
    "Energy & oil and gas": [
        "TANESCO", "TPDC", "Puma Energy Tanzania", "Oryx Energies", "TotalEnergies Tanzania",
        "Camel Oil", "GBP Tanzania", "Lake Oil", "Equinor Tanzania", "Songas", "Symbion Power",
        "Rural Energy Agency (REA)", "EWURA",
    ],
    "Manufacturing & FMCG": [
        "Tanzania Breweries (TBL Group)", "Serengeti Breweries", "Coca-Cola Kwanza",
        "Bonite Bottlers (Pepsi)", "Bakhresa Group (Azam)", "Dangote Cement Tanzania",
        "Twiga Cement", "Tanga Cement (Simba)", "Kilombero Sugar (Illovo)", "Kagera Sugar",
        "Mtibwa Sugar", "TPC Limited", "MeTL Group", "A-One Products & Bottlers",
        "Mount Meru Millers", "Tanzania Cigarette Company", "Unilever Tanzania",
        "Darsh Industries", "Kioo Limited", "Alaf Limited", "Tanzania Distilleries",
        "Murzah Wire Products", "NIDA Textile", "Sunflag Tanzania", "21st Century Food & Packaging",
        "Bidco Tanzania", "Unga Limited", "Diageo Tanzania",
    ],
    "Retail, distribution & automotive": [
        "Shoppers Plaza", "Village Supermarket", "Imalaseko Supermarket", "CFAO Motors (Toyota Tanzania)",
        "Motormart", "Export Trading Group (ETG)", "Olam Tanzania", "Yara Tanzania",
        "Amiran Tanzania", "Silverlands Tanzania",
    ],
    "Aviation, transport & logistics": [
        "Air Tanzania", "Precision Air", "Coastal Aviation", "Auric Air", "Tanzania Railways (TRC)",
        "TAZARA", "Tanzania Ports Authority (TPA)", "Tanzania Airports Authority (TAA)",
        "Tanzania Civil Aviation Authority (TCAA)", "UDA Rapid Transit (UDART)", "DART Dar es Salaam",
        "Azam Marine", "DHL Tanzania", "Swissport Tanzania", "G4S Tanzania",
    ],
    "Hotels & tourism": [
        "Serena Hotels", "Hyatt Regency Dar es Salaam", "Melia Zanzibar", "Gran Melia Arusha",
        "Four Seasons Safari Lodge Serengeti", "&Beyond", "Singita Grumeti", "Mount Meru Hotel",
        "Sea Cliff Hotel", "Tanzania Tourist Board", "TANAPA", "Ngorongoro Conservation Area Authority",
        "Tanzania Wildlife Management Authority (TAWA)",
    ],
    "Government & regulators": [
        "Tanzania Revenue Authority (TRA)", "TCRA", "TANROADS", "TARURA", "DAWASA", "DAWASCO",
        "Tanzania Buildings Agency (TBA)", "Tanzania Bureau of Standards (TBS)",
        "Tanzania Medicines and Medical Devices Authority (TMDA)", "Medical Stores Department (MSD)",
        "National Bureau of Statistics (NBS)", "TASAF", "COSTECH", "BRELA", "Tanzania Investment Centre (TIC)",
        "Dar es Salaam Stock Exchange (DSE)", "Capital Markets and Securities Authority (CMSA)",
        "e-Government Authority (eGA)", "Tanzania Meteorological Authority (TMA)",
        "Tanzania Forest Services (TFS)", "Public Service Recruitment Secretariat (Ajira)",
        "Ministry of Health", "Ministry of Education", "Ministry of Finance", "Ministry of Water",
        "Local Government Authorities (Councils)", "East African Community (EAC)",
    ],
    "Universities & colleges": [
        "University of Dar es Salaam (UDSM)", "University of Dodoma (UDOM)", "Sokoine University of Agriculture (SUA)",
        "Muhimbili University (MUHAS)", "Ardhi University", "Open University of Tanzania (OUT)",
        "Mzumbe University", "Nelson Mandela African Institution (NM-AIST)", "St. Augustine University (SAUT)",
        "Tumaini University", "Dar es Salaam Institute of Technology (DIT)", "Institute of Finance Management (IFM)",
        "College of Business Education (CBE)", "Dar es Salaam University College of Education (DUCE)",
        "Aga Khan University",
    ],
    "Hospitals & health": [
        "Muhimbili National Hospital", "Benjamin Mkapa Hospital", "Bugando Medical Centre",
        "KCMC (Kilimanjaro Christian Medical Centre)", "Aga Khan Hospital", "Hindu Mandal Hospital",
        "Regency Medical Centre", "Shifaa Pan African Hospital", "Muhimbili Orthopaedic Institute (MOI)",
        "Ocean Road Cancer Institute", "Jakaya Kikwete Cardiac Institute (JKCI)", "Ifakara Health Institute",
        "Emerging Health Initiatives (EHI)",
    ],
    "UN, NGOs & development": [
        "UNICEF Tanzania", "UNDP Tanzania", "UNFPA", "WHO Tanzania", "World Bank", "World Food Programme (WFP)",
        "FAO Tanzania", "UNHCR", "UN Women", "IOM", "ILO", "USAID", "FHI 360", "PATH", "Jhpiego", "Pact",
        "Plan International", "Save the Children", "World Vision Tanzania", "CARE International", "Oxfam",
        "ActionAid", "Concern Worldwide", "Population Services International (PSI)", "Pathfinder International",
        "Amref Health Africa", "EGPAF", "CDC Tanzania", "Aga Khan Foundation", "BRAC", "TechnoServe",
        "One Acre Fund", "Catholic Relief Services (CRS)", "GIZ Tanzania", "JICA", "SNV", "VSO",
        "EngenderHealth", "IntraHealth", "MSI Tanzania", "Tanzania Red Cross Society",
        "African Development Bank", "ECSA Health Community",
    ],
    "Consulting & professional services": [
        "Deloitte Tanzania", "PwC Tanzania", "KPMG Tanzania", "EY Tanzania", "BDO East Africa",
    ],
}

OPTIONS["targetCompanies"] = [c for group in COMPANIES_BY_SECTOR.values() for c in group]

# ---- Profile page lists ("what you have") -------------------------------------
from .profile_taxonomy import PROFILE_OPTIONS  # noqa: E402

_NOT_A_HOME = {"Anywhere in Tanzania", "East Africa (Kenya, Uganda, Rwanda)", "International"}
OPTIONS["profile"] = {
    **PROFILE_OPTIONS,
    "regions": [place for place in OPTIONS["locations"] if place not in _NOT_A_HOME] + ["Outside Tanzania"],
}
