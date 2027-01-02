export type Lang = "en" | "hi" | "te";

export interface AppLanguage {
  code: string;
  nativeName: string;
  englishName: string;
  regions: string;
  stateCodes?: string[];
}

export const INDIAN_LANGUAGES: AppLanguage[] = [
  { code: "te", nativeName: "తెలుగు", englishName: "Telugu", regions: "Andhra Pradesh, Telangana", stateCodes: ["AP", "TS", "TG", "ASR"] },
  { code: "en", nativeName: "English", englishName: "English", regions: "All India", stateCodes: ["GOI", "IN"] },
  { code: "hi", nativeName: "हिन्दी", englishName: "Hindi", regions: "UP, MP, Bihar, RJ, JH, CG, DL, HR, HP, UK", stateCodes: ["UP", "MP", "BR", "RJ", "JH", "CG", "DL", "HR", "HP", "UK", "UT"] },
  { code: "ta", nativeName: "தமிழ்", englishName: "Tamil", regions: "Tamil Nadu, Puducherry", stateCodes: ["TN", "PY"] },
  { code: "kn", nativeName: "ಕನ್ನಡ", englishName: "Kannada", regions: "Karnataka", stateCodes: ["KA"] },
  { code: "ml", nativeName: "മലയാളം", englishName: "Malayalam", regions: "Kerala, Lakshadweep", stateCodes: ["KL", "LD"] },
  { code: "mr", nativeName: "मराठी", englishName: "Marathi", regions: "Maharashtra", stateCodes: ["MH"] },
  { code: "bn", nativeName: "বাংলা", englishName: "Bengali", regions: "West Bengal, Tripura", stateCodes: ["WB", "TR"] },
  { code: "gu", nativeName: "ગુજરાતી", englishName: "Gujarati", regions: "Gujarat, DNH & DD", stateCodes: ["GJ", "DN", "DD"] },
  { code: "or", nativeName: "ଓଡ଼ିଆ", englishName: "Odia", regions: "Odisha", stateCodes: ["OD", "OR"] },
  { code: "pa", nativeName: "ਪੰਜਾਬੀ", englishName: "Punjabi", regions: "Punjab, Chandigarh", stateCodes: ["PB", "CH"] },
  { code: "as", nativeName: "অসমীয়া", englishName: "Assamese", regions: "Assam", stateCodes: ["AS"] },
  { code: "ur", nativeName: "اردو", englishName: "Urdu", regions: "Jammu & Kashmir, Telangana", stateCodes: ["UR"] },
  { code: "mai", nativeName: "मैथिली", englishName: "Maithili", regions: "Bihar, Jharkhand" },
  { code: "sat", nativeName: "ᱥᱟᱱᱛᱟᱲᱤ", englishName: "Santali", regions: "Jharkhand, Odisha, WB" },
  { code: "ks", nativeName: "کٲشُر", englishName: "Kashmiri", regions: "Jammu & Kashmir", stateCodes: ["JK"] },
  { code: "ne", nativeName: "नेपाली", englishName: "Nepali", regions: "Sikkim, Darjeeling", stateCodes: ["SK"] },
  { code: "kok", nativeName: "कोंकणी", englishName: "Konkani", regions: "Goa", stateCodes: ["GA"] },
  { code: "sd", nativeName: "سنڌي", englishName: "Sindhi", regions: "Gujarat, Maharashtra" },
  { code: "doi", nativeName: "डोगरी", englishName: "Dogri", regions: "Jammu" },
  { code: "mni", nativeName: "মৈতৈলোন্", englishName: "Manipuri (Meitei)", regions: "Manipur", stateCodes: ["MN"] },
  { code: "brx", nativeName: "बड़ो", englishName: "Bodo", regions: "Bodoland, Assam" },
  { code: "sa", nativeName: "संस्कृतम्", englishName: "Sanskrit", regions: "Classical / All India" },
];

export function detectPriorityLanguage(
  govId?: string,
  district?: string,
  state?: string
): { code: string; reason: string } {
  const rawId = (govId ?? "").trim().toUpperCase();
  if (rawId) {
    const tokens = rawId.split(/[-/_ ]+/).filter(Boolean);
    for (const tok of tokens) {
      const match = INDIAN_LANGUAGES.find((l) => l.stateCodes?.includes(tok));
      if (match) return { code: match.code, reason: `Gov ID (${tok}) · ${match.englishName}` };
    }
    if (rawId.startsWith("91-28")) return { code: "te", reason: "ABHA (AP/ASR) · Telugu" };
    if (rawId.startsWith("91-48")) return { code: "or", reason: "ABHA (Odisha) · Odia" };
  }
  const loc = `${state ?? ""} ${district ?? ""}`.toLowerCase();
  const rules: [string[], string, string][] = [
    [["alluri", "sitharama", "andhra", "telangana", "paderu", "visakhapatnam", "hyderabad"], "te", "Region · Telugu"],
    [["odisha", "orissa", "koraput", "malkangiri", "bhubaneswar"], "or", "Region · Odia"],
    [["tamil", "chennai", "madurai", "puducherry"], "ta", "Region · Tamil"],
    [["karnataka", "bengaluru", "mysuru"], "kn", "Region · Kannada"],
    [["kerala", "thiruvananthapuram", "kochi"], "ml", "Region · Malayalam"],
    [["maharashtra", "mumbai", "pune", "nagpur", "gadchiroli"], "mr", "Region · Marathi"],
    [["west bengal", "kolkata", "tripura", "agartala"], "bn", "Region · Bengali"],
    [["gujarat", "ahmedabad", "surat"], "gu", "Region · Gujarati"],
    [["punjab", "chandigarh", "amritsar"], "pa", "Region · Punjabi"],
    [["assam", "guwahati", "dispur"], "as", "Region · Assamese"],
    [["goa", "panaji"], "kok", "Region · Konkani"],
    [["manipur", "imphal"], "mni", "Region · Manipuri"],
    [["sikkim", "gangtok"], "ne", "Region · Nepali"],
    [["jammu", "kashmir", "srinagar"], "ks", "Region · Kashmiri"],
    [["jharkhand", "chhattisgarh", "madhya pradesh", "uttar pradesh", "bihar", "rajasthan", "delhi", "haryana", "himachal", "uttarakhand"], "hi", "Region · Hindi"],
  ];
  for (const [keys, code, reason] of rules) {
    if (keys.some((k) => loc.includes(k))) return { code, reason };
  }
  return { code: "te", reason: "Default · Telugu (AP/ASR)" };
}

export function orderedLanguages(priorityCode: string): AppLanguage[] {
  const byCode = new Map(INDIAN_LANGUAGES.map((l) => [l.code, l]));
  const seen = new Set<string>();
  const out: AppLanguage[] = [];
  const add = (c: string) => {
    const item = byCode.get(c);
    if (item && !seen.has(c)) {
      seen.add(c);
      out.push(item);
    }
  };
  add(priorityCode);
  add("te");
  add("en");
  add("hi");
  INDIAN_LANGUAGES.forEach((l) => add(l.code));
  return out;
}

export function toUiLang(code: string): Lang {
  if (code === "te") return "te";
  if (["hi", "mai", "ne", "doi", "brx", "sa"].includes(code)) return "hi";
  return "en";
}

export const dict = {
  en: {
    skip: "Skip to Main Content",
    screenReader: "Screen Reader Access",
    goi: "Government of India • Govt. of Andhra Pradesh",
    mohfw: "Ministry of Health & Family Welfare",
    ncvbdc: "National Center for Vector Borne Diseases Control (NCVBDC)",
    subTitle: "ASR District Launch Portal (Alluri Sitharama Raju, AP) • IHIP & ICMR-NIMR CDSS",
    navGis: "GIS Foci & RRT Command",
    navIhip: "IHIP M1–M4 Surveillance",
    navInspections: "9-Pt Inspection",
    navCalendar: "Work Calendar",
    navPhcRanking: "PHC Ranking & KPIs",
    navDistrictReview: "District Review",
    navFieldOps: "Field Ops & Alerts",
    navEntomology: "Entomology & Training",
    navStock: "Stock & VC1–VC6",
    navHazards: "Cleanup & Hazards",
    navCompliance: "ABDM, DPDP & STQC Compliance",
    myDuties: "My Duties (L1–L8)",
    newCaseBtn: "+ Log New Fever Case (EDCT)",
    kpiTested: "Total Suspects Tested",
    kpiPositive: "Active Positive Cases",
    kpiImported: "Imported Cases",
    kpiAdherence: "14-Day PQ Adherence",
    kpiTpr: "Test Positivity Rate (TPR)",
    footerOwner: "Content Owned & Managed by NCVBDC, MoHFW, Government of India & DMHO ASR District (AP)",
    footerWim: "Web Information Manager (WIM): Director (NCVBDC) / DMHO ASR | Last Updated: 28 Dec 2026",
    bannerBadge: "PUBLIC HEALTH ADVISORY • NCVBDC & DMHO ASR",
    bannerTitle: "Malaria-Mukt ASR 2027 — Prevention & Public Health Awareness",
    bannerSubtitle: "National Framework for Malaria Elimination (NFME) • Alluri Sitharama Raju District Tribal & Agency Area Campaign",
    prev1Title: "LLIN Bed Nets",
    prev1Desc: "Sleep under Long-Lasting Insecticidal Nets every night.",
    prev2Title: "Friday Dry Day",
    prev2Desc: "Empty & scrub water containers every Friday (NCVBDC 26 Sep 2025 advisory) & support fortnightly house-to-house active surveillance.",
    prev3Title: "24-Hour Free RDT",
    prev3Desc: "Test every fever within 24 hours via your Village ASHA / ANM / PHC.",
    prev4Title: "Complete Radical Cure",
    prev4Desc: "Finish the full 3-day ACT or 14-day Primaquine course; never stop early.",
    helplineLabel: "104 AP Health Helpline & District RRT Emergency",
    helplineDetail: "DMHO Control Room: 104 / 108",
  },
  hi: {
    skip: "मुख्य सामग्री पर जाएं",
    screenReader: "स्क्रीन रीडर एक्सेस",
    goi: "भारत सरकार • आंध्र प्रदेश सरकार",
    mohfw: "स्वास्थ्य एवं परिवार कल्याण मंत्रालय",
    ncvbdc: "राष्ट्रीय वेक्टर जनित रोग नियंत्रण केंद्र (NCVBDC)",
    subTitle: "ASR जिला लॉन्च पोर्टल (अल्लूरी सीताराम राजू, आंध्र प्रदेश) • IHIP एवं ICMR-NIMR",
    navGis: "GIS फ़ोसी एवं RRT कमांड",
    navIhip: "IHIP M1–M4 निगरानी",
    navInspections: "9-सूत्री निरीक्षण",
    navCalendar: "कार्य कैलेंडर",
    navPhcRanking: "PHC रैंकिंग एवं KPI",
    navDistrictReview: "जिला समीक्षा",
    navFieldOps: "फील्ड ऑप्स एवं अलर्ट",
    navEntomology: "कीटविज्ञान एवं प्रशिक्षण",
    navStock: "स्टॉक एवं VC1–VC6",
    navHazards: "सफाई एवं खतरे",
    navCompliance: "ABDM, DPDP एवं STQC अनुपालन",
    myDuties: "मेरे कर्तव्य (L1–L8)",
    newCaseBtn: "+ नया बुखार मामला दर्ज करें (EDCT)",
    kpiTested: "कुल संदिग्ध परीक्षण",
    kpiPositive: "सक्रिय पॉजिटिव मामले",
    kpiImported: "आयातित मामले",
    kpiAdherence: "14-दिवसीय PQ अनुपालन",
    kpiTpr: "परीक्षण पॉजिटिविटी दर (TPR)",
    footerOwner: "सामग्री स्वामित्व एवं प्रबंधन: NCVBDC, स्वास्थ्य एवं परिवार कल्याण मंत्रालय, भारत सरकार",
    footerWim: "वेब सूचना प्रबंधक (WIM): निदेशक (NCVBDC) | अंतिम अद्यतन: 28 दिसंबर 2026",
    bannerBadge: "जन स्वास्थ्य परामर्श • NCVBDC एवं DMHO ASR",
    bannerTitle: "मलेरिया-मुक्त ASR 2027 — रोकथाम एवं जन स्वास्थ्य जागरूकता",
    bannerSubtitle: "राष्ट्रीय मलेरिया उन्मूलन रूपरेखा (NFME) • अल्लूरी सीताराम राजू जिला जनजातीय एवं एजेंसी क्षेत्र अभियान",
    prev1Title: "LLIN मच्छरदानी",
    prev1Desc: "हर रात दीर्घकालिक कीटनाशक मच्छरदानी (LLIN) के अंदर सोएं।",
    prev2Title: "शुक्रवार ड्राई डे (सूखा दिवस)",
    prev2Desc: "एनोफिलीज़ प्रजनन रोकने हेतु हर शुक्रवार (NCVBDC 26 सितम्बर 2025 सलाह) पानी के बर्तन खाली कर रगड़ें व पाक्षिक घर-घर सक्रिय निगरानी में सहयोग करें।",
    prev3Title: "24 घंटे में निःशुल्क RDT जांच",
    prev3Desc: "किसी भी बुखार की 24 घंटे के भीतर ग्राम आशा / ANM / PHC से निःशुल्क जांच कराएं।",
    prev4Title: "पूर्ण रेडिकल उपचार",
    prev4Desc: "3-दिवसीय ACT या 14-दिवसीय प्राइमाक्विन कोर्स पूरा करें; बीच में न छोड़ें।",
    helplineLabel: "104 आंध्र प्रदेश स्वास्थ्य हेल्पलाइन एवं जिला RRT आपातकालीन सेवा",
    helplineDetail: "DMHO नियंत्रण कक्ष: 104 / 108",
  },
  te: {
    skip: "ప్రధాన కంటెంట్‌కు వెళ్ళండి",
    screenReader: "స్క్రీన్ రీడర్ యాక్సెస్",
    goi: "భారత ప్రభుత్వం • ఆంధ్రప్రదేశ్ ప్రభుత్వం",
    mohfw: "ఆరోగ్య మరియు కుటుంబ సంక్షేమ మంత్రిత్వ శాఖ",
    ncvbdc: "జాతీయ వెక్టర్ బోర్న్ వ్యాధుల నియంత్రణ కేంద్రం (NCVBDC)",
    subTitle: "ASR జిల్లా లాంచ్ పోర్టల్ (అల్లూరి సీతారామ రాజు జిల్లా) • IHIP & ICMR-NIMR",
    navGis: "GIS ఫోసీ & RRT కమాండ్",
    navIhip: "IHIP M1–M4 పర్యవేక్షణ",
    navInspections: "9-అంశాల తనిఖీ",
    navCalendar: "వర్క్ క్యాలెండర్",
    navPhcRanking: "PHC ర్యాంకింగ్ & KPIలు",
    navDistrictReview: "జిల్లా సమీక్ష",
    navFieldOps: "ఫీల్డ్ ఆప్స్ & అలర్ట్స్",
    navEntomology: "ఎంటమాలజీ & శిక్షణ",
    navStock: "స్టాక్ & VC1–VC6",
    navHazards: "శుభ్రత & ప్రమాదాలు",
    navCompliance: "ABDM, DPDP & STQC అనుమతులు",
    myDuties: "నా బాధ్యతలు (L1–L8)",
    newCaseBtn: "+ కొత్త జ్వరం కేసు నమోదు (EDCT)",
    kpiTested: "మొత్తం పరీక్షించిన కేసులు",
    kpiPositive: "యాక్టివ్ పాజిటివ్ కేసులు",
    kpiImported: "దిగుమతి కేసులు",
    kpiAdherence: "14-రోజుల PQ అనుసరణ",
    kpiTpr: "పాజిటివిటీ రేటు (TPR)",
    footerOwner: "నిర్వహణ: NCVBDC, భారత ప్రభుత్వం & DMHO అల్లూరి సీతారామ రాజు జిల్లా (AP)",
    footerWim: "వెబ్ ఇన్ఫర్మేషన్ మేనేజర్ (WIM): DMHO ASR | చివరి నవీకరణ: 28 డిసెంబర్ 2026",
    bannerBadge: "ప్రజా ఆరోగ్య సూచన • NCVBDC & DMHO ASR",
    bannerTitle: "మలేరియా-ముక్త్ ASR 2027 — నివారణ & ప్రజా ఆరోగ్య అవగాహన",
    bannerSubtitle: "జాతీయ మలేరియా నిర్మూలన ప్రణాళిక (NFME) • అల్లూరి సీతారామ రాజు జిల్లా గిరిజన & ఏజెన్సీ ప్రాంత ప్రచారం",
    prev1Title: "LLIN దోమతెరలు",
    prev1Desc: "ప్రతి రాత్రి దీర్ఘకాలిక క్రిమిసంహారక దోమతెర (LLIN) కింద నిద్రించండి.",
    prev2Title: "శుక్రవారం డ్రై డే",
    prev2Desc: "అనాఫిలిస్ దోమల పెరుగుదలను ఆపడానికి ప్రతి శుక్రవారం (NCVBDC 26 సెప్టెంబర్ 2025 సూచన) నీటి పాత్రలను ఖాళీ చేసి శుభ్రం చేయండి & పక్షం రోజుల ఇంటింటి జ్వర సర్వేలో పాల్గొనండి.",
    prev3Title: "24 గంటల్లో ఉచిత RDT పరీక్ష",
    prev3Desc: "ప్రతి జ్వరాన్ని 24 గంటల్లోపు గ్రామ ఆశా / ANM / PHC ద్వారా ఉచితంగా పరీక్షించుకోండి.",
    prev4Title: "పూర్తి రాడికల్ చికిత్స",
    prev4Desc: "పూర్తి 3-రోజుల ACT లేదా 14-రోజుల ప్రైమాక్విన్ కోర్సును పూర్తి చేయండి; మధ్యలో ఆపవద్దు.",
    helplineLabel: "104 AP ఆరోగ్య హెల్ప్‌లైన్ & జిల్లా RRT అత్యవసర సేవ",
    helplineDetail: "DMHO కంట్రోల్ రూమ్: 104 / 108",
  },
} as const;
