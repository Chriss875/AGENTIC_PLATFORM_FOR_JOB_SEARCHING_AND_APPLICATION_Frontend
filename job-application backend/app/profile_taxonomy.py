"""Option lists for the Profile page ("what you have").

Single-choice values are stable codes; the frontend shows the labels. Lists that
allow typing your own (fields of study, institutions, skills) are plain text.
"""

# Ordered from lowest to highest: the order is the rank used for "highest education".
EDUCATION_LEVELS = [
    {"value": "form4", "label": "Form IV (CSEE)", "group": "secondary"},
    {"value": "veta", "label": "VETA / NVA Level 1–3", "group": "veta"},
    {"value": "form6", "label": "Form VI (ACSEE)", "group": "secondary"},
    {"value": "nta4", "label": "Basic Technician Certificate (NTA 4)", "group": "tertiary"},
    {"value": "nta5", "label": "Technician Certificate (NTA 5)", "group": "tertiary"},
    {"value": "nta6", "label": "Ordinary Diploma (NTA 6)", "group": "tertiary"},
    {"value": "nta7", "label": "Higher Diploma (NTA 7)", "group": "tertiary"},
    {"value": "bachelor", "label": "Bachelor's Degree (NTA 8)", "group": "tertiary"},
    {"value": "pgd", "label": "Postgraduate Diploma", "group": "tertiary"},
    {"value": "master", "label": "Master's Degree (NTA 9)", "group": "tertiary"},
    {"value": "phd", "label": "PhD (NTA 10)", "group": "tertiary"},
]

RESULTS_BY_GROUP = {
    "secondary": ["Division I", "Division II", "Division III", "Division IV"],
    "veta": ["Grade I", "Grade II", "Grade III"],
    "tertiary": ["Distinction", "First class", "Upper second class", "Lower second class",
                 "Second class", "Merit", "Pass"],
}

EDUCATION_STATUS = [
    {"value": "completed", "label": "Completed"},
    {"value": "studying", "label": "Still studying"},
]

FIELDS_OF_STUDY = sorted({
    # Business & finance
    "Accounting", "Accountancy", "Finance", "Banking and Finance", "Business Administration",
    "Commerce", "Economics", "Marketing", "Human Resource Management", "Procurement and Supply",
    "Supply Chain Management", "Logistics and Transport", "Insurance and Risk Management",
    "Tax Management", "Entrepreneurship", "Project Management", "Office Management and Secretarial",
    "Records and Archives Management", "Public Administration", "Local Government Management",
    "Tourism Management", "Hospitality Management", "Culinary Arts", "Travel and Tourism",
    # Technology
    "Computer Science", "Information Technology", "Information Systems", "Computer Engineering",
    "Software Engineering", "Telecommunications Engineering", "Data Science", "Statistics",
    "Mathematics", "Actuarial Science",
    # Engineering & built environment
    "Civil Engineering", "Mechanical Engineering", "Electrical Engineering",
    "Electronics and Communication", "Mining Engineering", "Petroleum Engineering",
    "Chemical Engineering", "Biomedical Engineering", "Automotive Engineering",
    "Agricultural Engineering", "Water Resources Engineering", "Environmental Engineering",
    "Architecture", "Quantity Surveying", "Land Surveying", "Urban and Regional Planning",
    "Real Estate", "Building Construction", "Geology", "Heavy Equipment Operation",
    "Plumbing", "Electrical Installation", "Welding and Fabrication", "Motor Vehicle Mechanics",
    # Health
    "Medicine", "Nursing", "Nursing and Midwifery", "Clinical Medicine", "Pharmacy",
    "Pharmaceutical Sciences", "Medical Laboratory Sciences", "Public Health",
    "Environmental Health", "Radiography", "Physiotherapy", "Dental Surgery", "Optometry",
    "Nutrition and Dietetics", "Health Records and Information",
    # Agriculture & environment
    "Agriculture", "Agronomy", "Agricultural Economics", "Animal Science", "Animal Production",
    "Veterinary Medicine", "Aquaculture", "Fisheries", "Forestry", "Wildlife Management",
    "Environmental Science", "Food Science and Technology",
    # Education, social, law
    "Education", "Early Childhood Education", "Primary Education", "Education (Science)",
    "Education (Arts)", "Sociology", "Social Work", "Community Development",
    "Development Studies", "Psychology", "International Relations", "Political Science",
    "Law", "Legal Practice",
    # Media & arts
    "Mass Communication", "Journalism", "Public Relations", "Graphic Design",
    "Fine and Performing Arts", "Languages and Linguistics", "Kiswahili", "English",
    # Sciences
    "Biology", "Chemistry", "Physics", "Biotechnology", "Microbiology",
})

INSTITUTIONS = [
    # Universities
    "University of Dar es Salaam (UDSM)", "University of Dodoma (UDOM)",
    "Sokoine University of Agriculture (SUA)", "Muhimbili University (MUHAS)", "Ardhi University",
    "Mzumbe University", "Open University of Tanzania (OUT)",
    "Nelson Mandela African Institution (NM-AIST)", "Moshi Co-operative University (MoCU)",
    "Mbeya University of Science and Technology (MUST)", "State University of Zanzibar (SUZA)",
    "Dar es Salaam University College of Education (DUCE)", "Mkwawa University College of Education (MUCE)",
    "St. Augustine University (SAUT)", "St. John's University of Tanzania", "Tumaini University Makumira",
    "Kilimanjaro Christian Medical University College (KCMUCo)",
    "Catholic University of Health and Allied Sciences (CUHAS)", "Hubert Kairuki Memorial University",
    "Aga Khan University", "Ruaha Catholic University", "Teofilo Kisanji University",
    "University of Arusha", "Mount Meru University", "Muslim University of Morogoro",
    "Zanzibar University", "International Medical and Technological University (IMTU)",
    # Institutes & colleges
    "Institute of Finance Management (IFM)", "College of Business Education (CBE)",
    "Institute of Accountancy Arusha (IAA)", "Tanzania Institute of Accountancy (TIA)",
    "Dar es Salaam Institute of Technology (DIT)", "National Institute of Transport (NIT)",
    "Arusha Technical College (ATC)", "Institute of Rural Development Planning (IRDP)",
    "Institute of Social Work", "Local Government Training Institute (LGTI)",
    "Eastern and Southern African Management Institute (ESAMI)", "Tanzania Public Service College",
    "National College of Tourism", "College of African Wildlife Management (Mweka)",
    "Tengeru Institute of Community Development", "Water Institute", "Mineral Resources Institute",
    "Bank of Tanzania Academy", "Institute of Adult Education", "Ministry of Agriculture Training Institutes (MATI)",
    "Livestock Training Agency (LITA)", "VETA", "Outside Tanzania",
]

REGISTRATION_BODIES = [
    "NBAA (CPA)", "ACCA", "TNMC (Nurses and Midwives)", "Medical Council of Tanganyika (MCT)",
    "Pharmacy Council", "Allied Health Professions Council", "HLPC (Laboratory)",
    "ERB (Engineers)", "AQRB (Architects and Quantity Surveyors)", "CRB (Contractors)",
    "PSPTB (Procurement and Supplies)", "Tanganyika Law Society (Advocates)",
    "Veterinary Council of Tanzania", "Teachers' Professional Board", "NBMM (Materials Management)",
    "Tanzania Institute of Bankers", "Insurance Institute of Tanzania", "CIPS", "CIM", "PMI (PMP)",
]

REGISTRATION_STATUS = [
    {"value": "registered", "label": "Registered / licensed"},
    {"value": "in_progress", "label": "In progress or sitting exams"},
    {"value": "student", "label": "Student member"},
]

SKILLS = sorted({
    "Computer literacy", "Microsoft Office", "Microsoft Excel (advanced)", "Microsoft Word",
    "PowerPoint", "Google Workspace", "Typing", "Email and internet",
    "QuickBooks", "Sage", "Tally", "SAP", "Oracle", "Odoo", "Financial reporting", "Bookkeeping",
    "Budgeting", "Auditing", "Tax compliance", "IFRS", "Payroll",
    "Power BI", "Tableau", "SPSS", "Stata", "R", "Python", "SQL", "KoBoToolbox", "ODK",
    "DHIS2", "Data analysis", "Data entry", "GIS (ArcGIS / QGIS)", "AutoCAD", "Revit",
    "JavaScript", "React", "Java", "PHP", "Networking", "Cybersecurity", "IT support",
    "Customer service", "Sales", "Negotiation", "Digital marketing", "Social media management",
    "Content writing", "Graphic design", "Photography and video",
    "Project management", "Monitoring and evaluation", "Report writing", "Proposal writing",
    "Grant management", "Community mobilisation", "Training and facilitation",
    "Procurement (NeST)", "Inventory management", "Warehouse management", "Fleet management",
    "Supply chain management",
    "Leadership", "Team management", "Communication", "Problem solving", "Time management",
    "Patient care", "First aid", "Infection prevention", "Laboratory testing",
    "Teaching", "Lesson planning", "Curriculum development",
    "Heavy equipment operation", "Forklift operation", "Driving", "Electrical installation",
    "Welding", "Plumbing", "Machine maintenance", "Health and safety (HSE)",
    "Cooking", "Housekeeping", "Front office",
})

LANGUAGES = ["Kiswahili", "English", "French", "Arabic", "Portuguese", "Chinese (Mandarin)",
             "German", "Spanish", "Hindi", "Kinyarwanda", "Luganda", "Somali"]

LANGUAGE_LEVELS = [
    {"value": "basic", "label": "Basic"},
    {"value": "conversational", "label": "Conversational"},
    {"value": "fluent", "label": "Fluent"},
    {"value": "native", "label": "Native"},
]

LICENCE_CLASSES = [
    {"value": "A", "label": "A — Motorcycle"},
    {"value": "B", "label": "B — Car"},
    {"value": "C", "label": "C — Lorry / light goods"},
    {"value": "C1", "label": "C1 — Bus"},
    {"value": "D", "label": "D — Large vehicles"},
    {"value": "E", "label": "E — Heavy goods with trailer"},
]

EMPLOYMENT_TYPES = ["Full-time", "Part-time", "Contract", "Internship", "Field attachment",
                    "Volunteer", "Consultancy", "Self-employed"]

JOB_SEARCH_STATUS = ["Not specified", "Actively looking", "Open to opportunities", "Not looking"]

PROFILE_OPTIONS = {
    "educationLevels": EDUCATION_LEVELS,
    "resultsByGroup": RESULTS_BY_GROUP,
    "educationStatus": EDUCATION_STATUS,
    "fieldsOfStudy": FIELDS_OF_STUDY,
    "institutions": INSTITUTIONS,
    "registrationBodies": REGISTRATION_BODIES,
    "registrationStatus": REGISTRATION_STATUS,
    "skills": SKILLS,
    "languages": LANGUAGES,
    "languageLevels": LANGUAGE_LEVELS,
    "licenceClasses": LICENCE_CLASSES,
    "employmentTypes": EMPLOYMENT_TYPES,
    "jobSearchStatus": JOB_SEARCH_STATUS,
}
