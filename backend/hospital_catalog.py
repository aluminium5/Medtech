"""
Pan-India PM-JAY / state-scheme empanelled hospital catalog (seed master).

This is a curated platform directory of major public & private facilities
used for routing — not a live dump of all ~30,000 NHA listings.
Refresh via scrapers when portal access is available.
"""

from __future__ import annotations

from typing import Any

# state → list of (district, hospital_name, type PUBLIC|PRIVATE, nabh, specialties_key)
# specialties_key: full | surgical | medical | eye | cardiac | cancer | renal

SPEC_MAP: dict[str, list[str]] = {
    "full": [
        "Cardiology", "Orthopaedics", "Oncology", "Nephrology", "Neurology",
        "General Surgery", "General Medicine", "Ophthalmology", "ENT",
    ],
    "surgical": ["General Surgery", "Orthopaedics", "General Medicine", "Ophthalmology"],
    "medical": ["General Medicine", "Cardiology", "Nephrology", "Neurology"],
    "eye": ["Ophthalmology", "General Medicine"],
    "cardiac": ["Cardiology", "General Medicine", "General Surgery"],
    "cancer": ["Oncology", "General Medicine", "General Surgery"],
    "renal": ["Nephrology", "General Medicine"],
}

# Major facilities by state (district, name, PUBLIC/PRIVATE, nabh, spec_key)
CATALOG: dict[str, list[tuple[str, str, str, bool, str]]] = {
    "AN": [
        ("Port Blair", "GB Pant Hospital", "PUBLIC", False, "full"),
        ("Port Blair", "Andaman & Nicobar Islands Institute of Medical Sciences", "PUBLIC", True, "full"),
        ("Port Blair", "INHS Dhanvantari", "PUBLIC", False, "medical"),
    ],
    "AP": [
        ("Visakhapatnam", "King George Hospital", "PUBLIC", True, "full"),
        ("Visakhapatnam", "Care Hospitals Vizag", "PRIVATE", True, "full"),
        ("Vijayawada", "Government General Hospital Vijayawada", "PUBLIC", True, "full"),
        ("Guntur", "Government General Hospital Guntur", "PUBLIC", False, "surgical"),
        ("Tirupati", "SVIMS Tirupati", "PUBLIC", True, "full"),
        ("Kurnool", "Government General Hospital Kurnool", "PUBLIC", False, "medical"),
        ("Nellore", "ACSR Government Medical College Hospital", "PUBLIC", False, "full"),
        ("Rajahmundry", "Government General Hospital Rajahmundry", "PUBLIC", False, "surgical"),
        ("Visakhapatnam", "Apollo Hospitals Vizag", "PRIVATE", True, "cardiac"),
        ("Vijayawada", "Manipal Hospitals Vijayawada", "PRIVATE", True, "full"),
    ],
    "AR": [
        ("Itanagar", "Tomoriba State Hospital", "PUBLIC", False, "full"),
        ("Itanagar", "TRIHMS Naharlagun", "PUBLIC", True, "full"),
        ("Pasighat", "General Hospital Pasighat", "PUBLIC", False, "surgical"),
        ("Tawang", "District Hospital Tawang", "PUBLIC", False, "medical"),
    ],
    "AS": [
        ("Guwahati", "Gauhati Medical College Hospital", "PUBLIC", True, "full"),
        ("Guwahati", "Mahendra Mohan Choudhury Hospital", "PUBLIC", False, "surgical"),
        ("Dibrugarh", "Assam Medical College Hospital", "PUBLIC", True, "full"),
        ("Silchar", "Silchar Medical College Hospital", "PUBLIC", True, "full"),
        ("Jorhat", "Jorhat Medical College Hospital", "PUBLIC", False, "medical"),
        ("Guwahati", "Apollo Hospitals Guwahati", "PRIVATE", True, "full"),
        ("Guwahati", "Nemcare Hospital", "PRIVATE", True, "surgical"),
        ("Tezpur", "Kanaklata Civil Hospital", "PUBLIC", False, "surgical"),
    ],
    "BR": [
        ("Patna", "Patna Medical College Hospital", "PUBLIC", True, "full"),
        ("Patna", "IGIMS Patna", "PUBLIC", True, "full"),
        ("Patna", "Nalanda Medical College Hospital", "PUBLIC", False, "full"),
        ("Muzaffarpur", "Sri Krishna Medical College Hospital", "PUBLIC", False, "surgical"),
        ("Bhagalpur", "Jawaharlal Nehru Medical College Hospital", "PUBLIC", False, "medical"),
        ("Gaya", "ANMMCH Gaya", "PUBLIC", False, "surgical"),
        ("Patna", "Paras HMRI Hospital", "PRIVATE", True, "full"),
        ("Patna", "Medanta Patna", "PRIVATE", True, "cardiac"),
        ("Darbhanga", "DMCH Darbhanga", "PUBLIC", False, "full"),
    ],
    "CH": [
        ("Chandigarh", "PGIMER Chandigarh", "PUBLIC", True, "full"),
        ("Chandigarh", "Government Medical College & Hospital Sector 32", "PUBLIC", True, "full"),
        ("Chandigarh", "Fortis Hospital Mohali (CH access)", "PRIVATE", True, "full"),
        ("Chandigarh", "Max Super Speciality Hospital Mohali", "PRIVATE", True, "cardiac"),
    ],
    "CT": [
        ("Raipur", "Dr. Bhimrao Ambedkar Memorial Hospital", "PUBLIC", True, "full"),
        ("Raipur", "AIIMS Raipur", "PUBLIC", True, "full"),
        ("Bilaspur", "Chhattisgarh Institute of Medical Sciences", "PUBLIC", True, "full"),
        ("Durg", "District Hospital Durg", "PUBLIC", False, "surgical"),
        ("Raipur", "Ramkrishna Care Hospital", "PRIVATE", True, "full"),
        ("Bhilai", "JLN Hospital & Research Centre", "PRIVATE", True, "cardiac"),
        ("Jagdalpur", "District Hospital Jagdalpur", "PUBLIC", False, "medical"),
    ],
    "DH": [
        ("Daman", "Government Hospital Daman", "PUBLIC", False, "full"),
        ("Silvassa", "Shri Vinoba Bhave Civil Hospital", "PUBLIC", False, "surgical"),
        ("Diu", "Government Hospital Diu", "PUBLIC", False, "medical"),
    ],
    "DL": [
        ("New Delhi", "AIIMS New Delhi", "PUBLIC", True, "full"),
        ("New Delhi", "Safdarjung Hospital", "PUBLIC", True, "full"),
        ("New Delhi", "Lok Nayak Hospital", "PUBLIC", True, "full"),
        ("New Delhi", "GB Pant Hospital", "PUBLIC", True, "cardiac"),
        ("New Delhi", "RML Hospital", "PUBLIC", True, "full"),
        ("New Delhi", "Lady Hardinge Medical College Hospital", "PUBLIC", True, "surgical"),
        ("New Delhi", "Max Super Speciality Hospital Saket", "PRIVATE", True, "full"),
        ("New Delhi", "Fortis Escorts Heart Institute", "PRIVATE", True, "cardiac"),
        ("New Delhi", "Apollo Hospital Delhi", "PRIVATE", True, "full"),
        ("New Delhi", "Sir Ganga Ram Hospital", "PRIVATE", True, "full"),
        ("New Delhi", "Medanta Mediclinic Delhi", "PRIVATE", True, "full"),
        ("New Delhi", "BLK-Max Super Speciality Hospital", "PRIVATE", True, "cancer"),
    ],
    "GA": [
        ("Panaji", "Goa Medical College Hospital Bambolim", "PUBLIC", True, "full"),
        ("Margao", "Hospicio District Hospital", "PUBLIC", False, "surgical"),
        ("Vasco", "Asilo Hospital Mapusa", "PUBLIC", False, "medical"),
        ("Panaji", "Manipal Hospital Goa", "PRIVATE", True, "full"),
        ("Margao", "Victor Hospital", "PRIVATE", True, "surgical"),
    ],
    "GJ": [
        ("Ahmedabad", "Civil Hospital Ahmedabad", "PUBLIC", True, "full"),
        ("Ahmedabad", "UN Mehta Institute of Cardiology", "PUBLIC", True, "cardiac"),
        ("Ahmedabad", "Gujarat Cancer Research Institute", "PUBLIC", True, "cancer"),
        ("Surat", "New Civil Hospital Surat", "PUBLIC", True, "full"),
        ("Vadodara", "SSG Hospital Vadodara", "PUBLIC", True, "full"),
        ("Rajkot", "PDU Medical College Hospital", "PUBLIC", False, "surgical"),
        ("Ahmedabad", "Apollo Hospitals Ahmedabad", "PRIVATE", True, "full"),
        ("Ahmedabad", "Sterling Hospital", "PRIVATE", True, "full"),
        ("Surat", "Kiran Multi Super Speciality Hospital", "PRIVATE", True, "cardiac"),
        ("Gandhinagar", "GMERS Medical College Hospital", "PUBLIC", True, "medical"),
        ("Bhavnagar", "Sir T Hospital Bhavnagar", "PUBLIC", False, "surgical"),
        ("Jamnagar", "GG Hospital Jamnagar", "PUBLIC", False, "full"),
    ],
    "HR": [
        ("Gurugram", "Civil Hospital Gurugram", "PUBLIC", False, "surgical"),
        ("Gurugram", "Medanta The Medicity", "PRIVATE", True, "full"),
        ("Gurugram", "Fortis Memorial Research Institute", "PRIVATE", True, "full"),
        ("Gurugram", "Artemis Hospital", "PRIVATE", True, "full"),
        ("Faridabad", "ESIC Medical College Hospital", "PUBLIC", True, "full"),
        ("Rohtak", "PGIMS Rohtak", "PUBLIC", True, "full"),
        ("Hisar", "General Hospital Hisar", "PUBLIC", False, "medical"),
        ("Karnal", "Kalpana Chawla Government Medical College", "PUBLIC", True, "surgical"),
        ("Panchkula", "Command Hospital Chandimandir access", "PUBLIC", False, "medical"),
    ],
    "HP": [
        ("Shimla", "IGMC Shimla", "PUBLIC", True, "full"),
        ("Shimla", "Deen Dayal Upadhyay Hospital", "PUBLIC", False, "surgical"),
        ("Kangra", "Dr. RPGMC Tanda", "PUBLIC", True, "full"),
        ("Mandi", "SLBS Government Medical College Hospital", "PUBLIC", False, "medical"),
        ("Dharamshala", "Zonal Hospital Dharamshala", "PUBLIC", False, "surgical"),
        ("Shimla", "Indus Hospital Shimla", "PRIVATE", True, "surgical"),
    ],
    "JK": [
        ("Srinagar", "SMHS Hospital", "PUBLIC", True, "full"),
        ("Srinagar", "SKIMS Soura", "PUBLIC", True, "full"),
        ("Jammu", "Government Medical College Hospital Jammu", "PUBLIC", True, "full"),
        ("Jammu", "Acharya Shri Chander College of Medical Sciences", "PRIVATE", True, "full"),
        ("Anantnag", "District Hospital Anantnag", "PUBLIC", False, "surgical"),
        ("Baramulla", "District Hospital Baramulla", "PUBLIC", False, "medical"),
        ("Srinagar", "Noora Hospital", "PRIVATE", True, "cardiac"),
    ],
    "JH": [
        ("Ranchi", "RIMS Ranchi", "PUBLIC", True, "full"),
        ("Ranchi", "Rajendra Institute of Medical Sciences Emergency", "PUBLIC", True, "surgical"),
        ("Jamshedpur", "MGM Medical College Hospital", "PUBLIC", True, "full"),
        ("Jamshedpur", "Tata Main Hospital", "PRIVATE", True, "full"),
        ("Dhanbad", "Patliputra Medical College Hospital", "PUBLIC", False, "medical"),
        ("Bokaro", "Bokaro General Hospital", "PUBLIC", False, "surgical"),
        ("Ranchi", "Medanta Ranchi", "PRIVATE", True, "cardiac"),
    ],
    "KA": [
        ("Bengaluru", "Victoria Hospital", "PUBLIC", True, "full"),
        ("Bengaluru", "Bowring & Lady Curzon Hospital", "PUBLIC", False, "surgical"),
        ("Bengaluru", "Kidwai Memorial Institute of Oncology", "PUBLIC", True, "cancer"),
        ("Bengaluru", "Sri Jayadeva Institute of Cardiovascular Sciences", "PUBLIC", True, "cardiac"),
        ("Bengaluru", "NIMHANS", "PUBLIC", True, "medical"),
        ("Mysuru", "KR Hospital Mysuru", "PUBLIC", True, "full"),
        ("Hubballi", "KIMS Hubballi", "PUBLIC", True, "full"),
        ("Mangaluru", "Wenlock District Hospital", "PUBLIC", False, "surgical"),
        ("Bengaluru", "Manipal Hospital Old Airport Road", "PRIVATE", True, "full"),
        ("Bengaluru", "Apollo Hospitals Bannerghatta", "PRIVATE", True, "full"),
        ("Bengaluru", "Narayana Health City", "PRIVATE", True, "cardiac"),
        ("Bengaluru", "Fortis Hospital Bannerghatta", "PRIVATE", True, "full"),
        ("Belagavi", "KLE Dr. Prabhakar Kore Hospital", "PRIVATE", True, "full"),
        ("Kalaburagi", "GIMS Kalaburagi", "PUBLIC", False, "medical"),
    ],
    "KL": [
        ("Thiruvananthapuram", "Medical College Hospital Trivandrum", "PUBLIC", True, "full"),
        ("Thiruvananthapuram", "SCTIMST", "PUBLIC", True, "cardiac"),
        ("Kochi", "General Hospital Ernakulam", "PUBLIC", True, "full"),
        ("Kozhikode", "Government Medical College Kozhikode", "PUBLIC", True, "full"),
        ("Thrissur", "Government Medical College Thrissur", "PUBLIC", True, "full"),
        ("Alappuzha", "TD Medical College Hospital", "PUBLIC", False, "surgical"),
        ("Kochi", "Amrita Institute of Medical Sciences", "PRIVATE", True, "full"),
        ("Kochi", "Aster Medcity", "PRIVATE", True, "full"),
        ("Thiruvananthapuram", "KIMS Hospital", "PRIVATE", True, "full"),
        ("Kollam", "District Hospital Kollam", "PUBLIC", False, "medical"),
        ("Kannur", "Government Medical College Kannur", "PUBLIC", False, "surgical"),
    ],
    "LA": [
        ("Leh", "SNM Hospital Leh", "PUBLIC", False, "full"),
        ("Kargil", "District Hospital Kargil", "PUBLIC", False, "surgical"),
        ("Leh", "Sonam Norboo Memorial Hospital Extension", "PUBLIC", False, "medical"),
    ],
    "LD": [
        ("Kavaratti", "Indira Gandhi Hospital", "PUBLIC", False, "full"),
        ("Minicoy", "Community Health Centre Minicoy", "PUBLIC", False, "medical"),
        ("Andrott", "Community Health Centre Andrott", "PUBLIC", False, "surgical"),
    ],
    "MP": [
        ("Bhopal", "Hamidia Hospital", "PUBLIC", True, "full"),
        ("Bhopal", "AIIMS Bhopal", "PUBLIC", True, "full"),
        ("Indore", "MY Hospital Indore", "PUBLIC", True, "full"),
        ("Indore", "Choithram Hospital", "PRIVATE", True, "full"),
        ("Jabalpur", "Netaji Subhash Chandra Bose Medical College Hospital", "PUBLIC", True, "full"),
        ("Gwalior", "JAH Group of Hospitals", "PUBLIC", False, "surgical"),
        ("Bhopal", "Bansal Hospital", "PRIVATE", True, "cardiac"),
        ("Indore", "Bombay Hospital Indore", "PRIVATE", True, "full"),
        ("Rewa", "Sanjay Gandhi Memorial Hospital", "PUBLIC", False, "medical"),
        ("Ujjain", "District Hospital Ujjain", "PUBLIC", False, "surgical"),
    ],
    "MH": [
        ("Mumbai", "KEM Hospital", "PUBLIC", True, "full"),
        ("Mumbai", "Sion Hospital (LTMMC)", "PUBLIC", True, "full"),
        ("Mumbai", "JJ Hospital", "PUBLIC", True, "full"),
        ("Mumbai", "Tata Memorial Hospital", "PUBLIC", True, "cancer"),
        ("Mumbai", "Nair Hospital", "PUBLIC", True, "surgical"),
        ("Mumbai", "Kokilaben Dhirubhai Ambani Hospital", "PRIVATE", True, "full"),
        ("Mumbai", "Hinduja Hospital", "PRIVATE", True, "full"),
        ("Mumbai", "Lilavati Hospital", "PRIVATE", True, "full"),
        ("Mumbai", "Fortis Hospital Mulund", "PRIVATE", True, "cardiac"),
        ("Pune", "Sassoon General Hospital", "PUBLIC", True, "full"),
        ("Pune", "Ruby Hall Clinic", "PRIVATE", True, "full"),
        ("Pune", "Jehangir Hospital", "PRIVATE", True, "surgical"),
        ("Pune", "Deenanath Mangeshkar Hospital", "PRIVATE", True, "full"),
        ("Nagpur", "Government Medical College & Hospital Nagpur", "PUBLIC", True, "full"),
        ("Nagpur", "AIIMS Nagpur", "PUBLIC", True, "full"),
        ("Nagpur", "Wockhardt Hospital Nagpur", "PRIVATE", True, "cardiac"),
        ("Nashik", "Civil Hospital Nashik", "PUBLIC", False, "surgical"),
        ("Aurangabad", "GHMC Aurangabad", "PUBLIC", True, "full"),
        ("Thane", "Civil Hospital Thane", "PUBLIC", False, "medical"),
        ("Kolhapur", "CPR Hospital Kolhapur", "PUBLIC", False, "surgical"),
        ("Solapur", "Civil Hospital Solapur", "PUBLIC", False, "medical"),
        ("Mumbai", "Breach Candy Hospital", "PRIVATE", True, "surgical"),
    ],
    "MN": [
        ("Imphal", "RIMS Imphal", "PUBLIC", True, "full"),
        ("Imphal", "JNIMS Porompat", "PUBLIC", True, "full"),
        ("Imphal", "Shija Hospitals", "PRIVATE", True, "full"),
        ("Churachandpur", "District Hospital Churachandpur", "PUBLIC", False, "surgical"),
        ("Thoubal", "District Hospital Thoubal", "PUBLIC", False, "medical"),
    ],
    "ML": [
        ("Shillong", "NEIGRIHMS", "PUBLIC", True, "full"),
        ("Shillong", "Civil Hospital Shillong", "PUBLIC", False, "surgical"),
        ("Tura", "Tura Civil Hospital", "PUBLIC", False, "medical"),
        ("Shillong", "Nazareth Hospital", "PRIVATE", True, "full"),
        ("Jowai", "Civil Hospital Jowai", "PUBLIC", False, "surgical"),
    ],
    "MZ": [
        ("Aizawl", "Civil Hospital Aizawl", "PUBLIC", True, "full"),
        ("Aizawl", "State Referral Hospital Falkawn", "PUBLIC", True, "full"),
        ("Lunglei", "Civil Hospital Lunglei", "PUBLIC", False, "surgical"),
        ("Champhai", "District Hospital Champhai", "PUBLIC", False, "medical"),
    ],
    "NL": [
        ("Kohima", "Naga Hospital Authority", "PUBLIC", True, "full"),
        ("Dimapur", "District Hospital Dimapur", "PUBLIC", False, "surgical"),
        ("Mokokchung", "Imkongliba Memorial District Hospital", "PUBLIC", False, "medical"),
        ("Kohima", "CIHSR Dimapur access", "PRIVATE", True, "full"),
    ],
    "OD": [
        ("Bhubaneswar", "SCB Medical College Hospital Cuttack", "PUBLIC", True, "full"),
        ("Bhubaneswar", "AIIMS Bhubaneswar", "PUBLIC", True, "full"),
        ("Bhubaneswar", "Capital Hospital", "PUBLIC", False, "surgical"),
        ("Cuttack", "Acharya Harihar Regional Cancer Centre", "PUBLIC", True, "cancer"),
        ("Berhampur", "MKCG Medical College Hospital", "PUBLIC", True, "full"),
        ("Rourkela", "Ispat General Hospital", "PUBLIC", False, "medical"),
        ("Bhubaneswar", "Apollo Hospitals Bhubaneswar", "PRIVATE", True, "full"),
        ("Bhubaneswar", "SUM Ultimate Medicare", "PRIVATE", True, "full"),
        ("Sambalpur", "VIMSAR Burla", "PUBLIC", True, "surgical"),
    ],
    "PY": [
        ("Puducherry", "JIPMER", "PUBLIC", True, "full"),
        ("Puducherry", "Indira Gandhi Government General Hospital", "PUBLIC", True, "full"),
        ("Karaikal", "Government General Hospital Karaikal", "PUBLIC", False, "surgical"),
        ("Puducherry", "Pondicherry Institute of Medical Sciences", "PRIVATE", True, "full"),
    ],
    "PB": [
        ("Ludhiana", "CMC Ludhiana", "PRIVATE", True, "full"),
        ("Ludhiana", "Dayanand Medical College Hospital", "PRIVATE", True, "full"),
        ("Amritsar", "Government Medical College Amritsar", "PUBLIC", True, "full"),
        ("Patiala", "Government Medical College Patiala", "PUBLIC", True, "full"),
        ("Jalandhar", "Civil Hospital Jalandhar", "PUBLIC", False, "surgical"),
        ("Mohali", "Fortis Hospital Mohali", "PRIVATE", True, "full"),
        ("Bathinda", "AIIMS Bathinda", "PUBLIC", True, "full"),
        ("Amritsar", "Fortis Escorts Hospital", "PRIVATE", True, "cardiac"),
        ("Ludhiana", "SPS Hospitals", "PRIVATE", True, "surgical"),
    ],
    "RJ": [
        ("Jaipur", "SMS Hospital", "PUBLIC", True, "full"),
        ("Jaipur", "JK Lon Hospital", "PUBLIC", False, "surgical"),
        ("Jaipur", "RUHS Hospital", "PUBLIC", True, "full"),
        ("Jodhpur", "MDM Hospital / AIIMS Jodhpur", "PUBLIC", True, "full"),
        ("Udaipur", "RNT Medical College Hospital", "PUBLIC", True, "full"),
        ("Kota", "MBS Hospital Kota", "PUBLIC", False, "medical"),
        ("Ajmer", "JLN Medical College Hospital", "PUBLIC", True, "surgical"),
        ("Jaipur", "Fortis Escorts Hospital Jaipur", "PRIVATE", True, "cardiac"),
        ("Jaipur", "Manipal Hospital Jaipur", "PRIVATE", True, "full"),
        ("Bikaner", "SP Medical College Hospital", "PUBLIC", False, "full"),
        ("Alwar", "District Hospital Alwar", "PUBLIC", False, "surgical"),
    ],
    "SK": [
        ("Gangtok", "STNM Hospital", "PUBLIC", True, "full"),
        ("Gangtok", "Central Referral Hospital Manipal Tadong", "PRIVATE", True, "full"),
        ("Namchi", "District Hospital Namchi", "PUBLIC", False, "surgical"),
        ("Gyalshing", "District Hospital Gyalshing", "PUBLIC", False, "medical"),
    ],
    "TN": [
        ("Chennai", "Rajiv Gandhi Government General Hospital", "PUBLIC", True, "full"),
        ("Chennai", "Stanley Medical College Hospital", "PUBLIC", True, "full"),
        ("Chennai", "Kilpauk Medical College Hospital", "PUBLIC", True, "surgical"),
        ("Chennai", "Government Royapettah Hospital", "PUBLIC", False, "medical"),
        ("Chennai", "Apollo Hospitals Greams Road", "PRIVATE", True, "full"),
        ("Chennai", "Fortis Malar Hospital", "PRIVATE", True, "cardiac"),
        ("Chennai", "MIOT International", "PRIVATE", True, "full"),
        ("Coimbatore", "Coimbatore Medical College Hospital", "PUBLIC", True, "full"),
        ("Coimbatore", "KG Hospital", "PRIVATE", True, "full"),
        ("Madurai", "Government Rajaji Hospital", "PUBLIC", True, "full"),
        ("Madurai", "Meenakshi Mission Hospital", "PRIVATE", True, "full"),
        ("Tiruchirappalli", "K.A.P. Viswanatham Government Medical College", "PUBLIC", False, "surgical"),
        ("Salem", "Government Mohan Kumaramangalam Medical College", "PUBLIC", True, "medical"),
        ("Vellore", "CMC Vellore", "PRIVATE", True, "full"),
        ("Thanjavur", "Thanjavur Medical College Hospital", "PUBLIC", False, "surgical"),
    ],
    "TS": [
        ("Hyderabad", "Osmania General Hospital", "PUBLIC", True, "full"),
        ("Hyderabad", "Gandhi Hospital Secunderabad", "PUBLIC", True, "full"),
        ("Hyderabad", "NIMS Hyderabad", "PUBLIC", True, "full"),
        ("Hyderabad", "MNJ Institute of Oncology", "PUBLIC", True, "cancer"),
        ("Hyderabad", "Apollo Hospitals Jubilee Hills", "PRIVATE", True, "full"),
        ("Hyderabad", "Yashoda Hospitals", "PRIVATE", True, "full"),
        ("Hyderabad", "Care Hospitals Banjara Hills", "PRIVATE", True, "cardiac"),
        ("Hyderabad", "KIMS Hospitals", "PRIVATE", True, "full"),
        ("Warangal", "Kakatiya Medical College Hospital", "PUBLIC", True, "full"),
        ("Nizamabad", "Government General Hospital Nizamabad", "PUBLIC", False, "surgical"),
        ("Karimnagar", "Chalmeda Anand Rao Institute", "PRIVATE", True, "medical"),
    ],
    "TR": [
        ("Agartala", "AGMC & GBP Hospital", "PUBLIC", True, "full"),
        ("Agartala", "IGM Hospital", "PUBLIC", False, "surgical"),
        ("Udaipur", "District Hospital Gomati", "PUBLIC", False, "medical"),
        ("Agartala", "ILS Hospitals Agartala", "PRIVATE", True, "full"),
        ("Dharmanagar", "District Hospital North Tripura", "PUBLIC", False, "surgical"),
    ],
    "UP": [
        ("Lucknow", "KGMU Lucknow", "PUBLIC", True, "full"),
        ("Lucknow", "SGPGIMS", "PUBLIC", True, "full"),
        ("Lucknow", "Balrampur Hospital", "PUBLIC", False, "surgical"),
        ("Varanasi", "IMS BHU Sir Sunderlal Hospital", "PUBLIC", True, "full"),
        ("Kanpur", "GSVM Medical College Hospital", "PUBLIC", True, "full"),
        ("Agra", "SN Medical College Hospital", "PUBLIC", True, "full"),
        ("Prayagraj", "MLN Medical College Hospital", "PUBLIC", False, "surgical"),
        ("Meerut", "LLRM Medical College Hospital", "PUBLIC", False, "medical"),
        ("Noida", "Fortis Hospital Noida", "PRIVATE", True, "full"),
        ("Noida", "Max Super Speciality Hospital Vaishali / Noida", "PRIVATE", True, "full"),
        ("Lucknow", "Apollo Medics Super Speciality", "PRIVATE", True, "cardiac"),
        ("Ghaziabad", "Yashoda Super Speciality Hospital", "PRIVATE", True, "surgical"),
        ("Gorakhpur", "BRD Medical College Hospital", "PUBLIC", True, "full"),
        ("Bareilly", "SRMS Hospital", "PRIVATE", True, "full"),
        ("Jhansi", "MLB Medical College Hospital", "PUBLIC", False, "surgical"),
    ],
    "UK": [
        ("Dehradun", "Doon Medical College Hospital", "PUBLIC", True, "full"),
        ("Dehradun", "AIIMS Rishikesh", "PUBLIC", True, "full"),
        ("Haldwani", "Government Medical College Haldwani", "PUBLIC", True, "full"),
        ("Haridwar", "District Hospital Haridwar", "PUBLIC", False, "surgical"),
        ("Dehradun", "Max Super Speciality Hospital Dehradun", "PRIVATE", True, "full"),
        ("Dehradun", "Synergy Institute", "PRIVATE", True, "cardiac"),
        ("Nainital", "Base Hospital Haldwani access", "PUBLIC", False, "medical"),
    ],
    "WB": [
        ("Kolkata", "SSKM / IPGMER", "PUBLIC", True, "full"),
        ("Kolkata", "Medical College Hospital Kolkata", "PUBLIC", True, "full"),
        ("Kolkata", "NRS Medical College Hospital", "PUBLIC", True, "full"),
        ("Kolkata", "RG Kar Medical College Hospital", "PUBLIC", True, "surgical"),
        ("Kolkata", "Chittaranjan National Cancer Institute", "PUBLIC", True, "cancer"),
        ("Kolkata", "Apollo Multispeciality Hospitals", "PRIVATE", True, "full"),
        ("Kolkata", "Fortis Hospital Anandapur", "PRIVATE", True, "full"),
        ("Kolkata", "AMRI Hospitals", "PRIVATE", True, "cardiac"),
        ("Howrah", "Howrah District Hospital", "PUBLIC", False, "surgical"),
        ("Siliguri", "North Bengal Medical College Hospital", "PUBLIC", True, "full"),
        ("Durgapur", "The Mission Hospital", "PRIVATE", True, "full"),
        ("Asansol", "District Hospital Asansol", "PUBLIC", False, "medical"),
        ("Kolkata", "Peerless Hospital", "PRIVATE", True, "surgical"),
    ],
}


def build_hospital_records(state_code: str) -> list[dict[str, Any]]:
    from india_states import state_scheme

    code = state_code.upper()
    scheme = state_scheme(code)
    schemes = ["PMJAY"] + ([scheme] if scheme else [])
    rows = CATALOG.get(code, [])
    out: list[dict[str, Any]] = []
    for i, (district, hname, htype, nabh, spec_key) in enumerate(rows, start=1):
        prefix = "PUB" if htype == "PUBLIC" else "PVT"
        out.append(
            {
                "hospital_id": f"{code}-{prefix}-{i:03d}",
                "hospital_name": hname,
                "state_code": code,
                "district": district,
                "hospital_type": htype,
                "nabh_accredited": nabh,
                "active_specialties": list(SPEC_MAP.get(spec_key, SPEC_MAP["surgical"])),
                "address": f"{district}, {code}",
                "pincode": "",
                "schemes": schemes,
                "active": True,
                "source_url": "https://hospitals.pmjay.gov.in/",
            }
        )
    return out


def all_catalog_records() -> list[dict[str, Any]]:
    from india_states import ALL_STATE_CODES

    rows: list[dict[str, Any]] = []
    for code in ALL_STATE_CODES:
        rows.extend(build_hospital_records(code))
    return rows


def catalog_stats() -> dict[str, Any]:
    rows = all_catalog_records()
    return {
        "hospitals_total": len(rows),
        "states": len({r["state_code"] for r in rows}),
        "public": sum(1 for r in rows if r["hospital_type"] == "PUBLIC"),
        "private": sum(1 for r in rows if r["hospital_type"] == "PRIVATE"),
        "nabh": sum(1 for r in rows if r["nabh_accredited"]),
    }
