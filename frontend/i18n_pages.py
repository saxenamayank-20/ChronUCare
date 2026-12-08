# English + Hindi text for the rest of the patient pages (the app offers only these two for now).
# key -> (English, Hindi). merged into i18n.S; other languages fall back to English for these keys.

# {n}, {date} etc get filled in by t(key, n=...) - keep the same names in the hindi text
PAGES = {
    # ---------- shared ----------
    "w_0": ("Don't share", "साझा न करें"),
    "w_7": ("7 days", "7 दिन"),
    "w_30": ("1 month", "1 महीना"),
    "w_90": ("3 months", "3 महीने"),
    "w_180": ("6 months", "6 महीने"),
    "w_365": ("1 year", "1 साल"),
    "w_730": ("2 years", "2 साल"),
    "days_n": ("{n} days", "{n} दिन"),
    "session_ended": ("Your session has ended. Please log in again.", "आपका सत्र ख़त्म हो गया है। कृपया फिर से लॉग इन करें।"),
    # ---------- landing + login ----------
    "l_welcome": ("Welcome to ChronUCare", "ChronUCare में आपका स्वागत है"),
    "l_who": ("Who's signing in today?", "आज कौन साइन इन कर रहा है?"),
    "l_patient": ("I'm a patient", "मैं मरीज़ हूँ"),
    "l_patient_d": (
        "Log how your gut feels, watch your trends, book a doctor and choose what you share.",
        "अपने पेट का हाल लिखें, अपनी प्रगति देखें, डॉक्टर बुक करें और तय करें कि क्या साझा करना है।",
    ),
    "l_doctor": ("I'm a doctor", "मैं डॉक्टर हूँ"),
    "l_doctor_d": (
        "See your appointments and the summaries patients agreed to share with you.",
        "अपनी अपॉइंटमेंट और मरीज़ों द्वारा आपके साथ साझा किए गए सारांश देखें।",
    ),
    "l_receptionist": ("I'm a receptionist", "मैं रिसेप्शनिस्ट हूँ"),
    "l_receptionist_d": (
        "Manage the clinic queue, complete visits and add prescription scans.",
        "क्लिनिक की सूची सँभालें, विज़िट पूरी करें और पर्चे स्कैन करें।",
    ),
    "l_foot": (
        "Patients and doctors sign in separately. A doctor only sees a patient's diary when that patient "
        "books with them and chooses to share. ChronUCare does not diagnose.",
        "मरीज़ और डॉक्टर अलग-अलग साइन इन करते हैं। डॉक्टर किसी मरीज़ की डायरी तभी देख सकते हैं जब मरीज़ "
        "उनसे अपॉइंटमेंट बुक करे और साझा करना चुने। ChronUCare बीमारी की पहचान नहीं करता।",
    ),
    "l_p_title": ("Patient sign in", "मरीज़ साइन इन"),
    "l_p_sub": (
        "Your diary, trends and appointments. Only you can see them.",
        "आपकी डायरी, प्रगति और अपॉइंटमेंट। इन्हें सिर्फ़ आप देख सकते हैं।",
    ),
    "l_d_title": ("Doctor sign in", "डॉक्टर साइन इन"),
    "l_d_sub": (
        "Your appointments, and the diaries patients chose to share with you.",
        "आपकी अपॉइंटमेंट, और मरीज़ों द्वारा आपके साथ साझा की गई डायरी।",
    ),
    "l_r_title": ("Receptionist sign in", "रिसेप्शनिस्ट साइन इन"),
    "l_r_sub": ("Manage appointments and add prescriptions after a visit.", "अपॉइंटमेंट सँभालें और विज़िट के बाद पर्चे जोड़ें।"),
    "l_hint_r": (
        "Receptionist accounts are set up by the clinic. Ask your doctor for their Doctor ID.",
        "रिसेप्शनिस्ट खाते क्लिनिक द्वारा बनाए जाते हैं। अपने डॉक्टर से उनकी Doctor ID माँगें।",
    ),
    "l_doctor_id": ("Doctor ID", "डॉक्टर ID"),
    "l_wrong_r": ("Wrong username, password, or Doctor ID.", "यूज़रनेम, पासवर्ड या Doctor ID गलत है।"),
    "l_user": ("Username", "यूज़रनेम"),
    "l_pass": ("Password", "पासवर्ड"),
    "l_signin": ("Sign in", "साइन इन करें"),
    "l_wrong": ("Wrong username or password.", "यूज़रनेम या पासवर्ड गलत है।"),
    "l_hint_p": (
        "New to ChronUCare? Create a patient account to get started.",
        "ChronUCare पर नए हैं? शुरू करने के लिए मरीज़ खाता बनाएँ।",
    ),
    "l_hint_d": ("Doctor accounts are provided by the clinic.", "डॉक्टर खाते क्लिनिक द्वारा दिए जाते हैं।"),
    "l_signup": ("Create a patient account", "मरीज़ खाता बनाएँ"),
    "l_signup_name": ("Full name", "पूरा नाम"),
    "l_signup_phone": ("Phone (optional)", "फ़ोन (ज़रूरी नहीं)"),
    "l_signup_email": ("Email (optional)", "ईमेल (ज़रूरी नहीं)"),
    "l_signup_area": ("Area or city (optional)", "इलाका या शहर (ज़रूरी नहीं)"),
    "l_signup_user": ("Choose a username", "यूज़रनेम चुनें"),
    "l_signup_pass": ("Choose a password (8+ characters)", "पासवर्ड चुनें (कम से कम 8 अक्षर)"),
    "l_signup_submit": ("Create account", "खाता बनाएँ"),
    "l_signup_success": ("Your account is ready.", "आपका खाता तैयार है।"),
    "l_all": ("← All sign-in options", "← सभी साइन-इन विकल्प"),
    "l_to_doctor": ("I'm a doctor →", "मैं डॉक्टर हूँ →"),
    "l_to_patient": ("I'm a patient →", "मैं मरीज़ हूँ →"),
    "l_to_receptionist": ("I'm a receptionist →", "मैं रिसेप्शनिस्ट हूँ →"),
    # ---------- my trends ----------
    "t_title": ("My trends", "मेरी प्रगति"),
    "t_symptoms": ("Symptom trends", "लक्षणों का रुझान"),
    "t_period": ("Show", "दिखाएँ"),
    "t_reports": ("Report trends", "रिपोर्ट का रुझान"),
    "t_reports_sub": (
        "Values read from your uploaded lab reports, or added by you.",
        "आपकी अपलोड की गई लैब रिपोर्ट से पढ़े गए, या आपके जोड़े हुए मान।",
    ),
    "t_notes": ("What this shows", "इसका मतलब क्या है"),
    "t_notes_disclaimer": (
        "These notes only describe your numbers. They are not a diagnosis. Ask your doctor what they mean for you.",
        "ये नोट्स सिर्फ़ आपके आँकड़े बताते हैं। यह कोई डायग्नोसिस नहीं है। इनका आपके लिए क्या मतलब है, यह अपने डॉक्टर से पूछें।",
    ),
    "t_no_entries": ("No diary entries in this period.", "इस अवधि में कोई डायरी एंट्री नहीं।"),
    "t_no_labs": (
        "No lab values yet. Upload a lab report in Reports & Prescriptions, or add a value below.",
        'अभी कोई लैब मान नहीं। "रिपोर्ट और पर्चे" में लैब रिपोर्ट अपलोड करें, या नीचे मान जोड़ें।',
    ),
    "t_add_value": ("Add a value yourself", "खुद मान जोड़ें"),
    "t_test": ("Test", "जाँच"),
    "t_value": ("Value", "मान"),
    "t_add": ("Add", "जोड़ें"),
    "t_usual": (
        "Usual range {low}–{high} {unit} (varies by lab)",
        "सामान्य सीमा {low}–{high} {unit} (लैब के अनुसार अलग हो सकती है)",
    ),
    "t_all_values": ("All values", "सभी मान"),
    "t_remove": ("Remove", "हटाएँ"),
    "t_from_report": ("from report", "रिपोर्ट से"),
    "t_typed": ("added by you", "आपने जोड़ा"),
    "m_stool": ("Toilet visits / day", "शौच / दिन"),
    "m_pain": ("Average pain", "औसत दर्द"),
    "m_blood": ("Days with blood", "खून वाले दिन"),
    "m_caption": (
        "Numbers are this week; the small number shows the change from last week.",
        "आँकड़े इस हफ़्ते के हैं; छोटा अंक पिछले हफ़्ते से बदलाव दिखाता है।",
    ),
    "ch_stool": ("Toilet visits", "शौच"),
    "ch_pain": ("Pain (0-10)", "दर्द (0-10)"),
    "ch_blood": ("Blood seen", "खून दिखा"),
    "ch_y": ("Count / score", "गिनती / स्कोर"),
    "ch_usual": ("Usual range", "सामान्य सीमा"),
    # notes under the symptom chart
    "n_stool_up": (
        "Toilet visits went up: {a} a day last week → {b} a day this week.",
        "शौच बढ़ा: पिछले हफ़्ते रोज़ {a} बार → इस हफ़्ते रोज़ {b} बार।",
    ),
    "n_stool_down": (
        "Toilet visits went down: {a} a day last week → {b} a day this week.",
        "शौच कम हुआ: पिछले हफ़्ते रोज़ {a} बार → इस हफ़्ते रोज़ {b} बार।",
    ),
    "n_stool_same": ("Toilet visits are steady at about {b} a day.", "शौच लगभग रोज़ {b} बार पर स्थिर है।"),
    "n_stool_max": ("Most toilet visits: {n} on {date}.", "सबसे ज़्यादा शौच: {date} को {n} बार।"),
    "n_pain_up": ("Pain went up: average {a} → {b} out of 10.", "दर्द बढ़ा: औसत {a} → {b} (10 में से)।"),
    "n_pain_down": ("Pain went down: average {a} → {b} out of 10.", "दर्द कम हुआ: औसत {a} → {b} (10 में से)।"),
    "n_pain_max": ("Worst pain: {n}/10 on {date}.", "सबसे तेज़ दर्द: {date} को {n}/10।"),
    "n_blood": ("Blood seen on {n} of {of} days logged.", "दर्ज किए गए {of} दिनों में से {n} दिन खून दिखा।"),
    "n_blood_recent": (
        "Blood on {n} of the last 7 days. Please tell your doctor.",
        "पिछले 7 दिनों में {n} दिन खून। कृपया डॉक्टर को बताएँ।",
    ),
    "n_no_blood": ("No blood seen in this period.", "इस अवधि में खून नहीं दिखा।"),
    "n_fever": ("Fever on {n} days.", "{n} दिन बुखार रहा।"),
    "n_urgency": ("Couldn't wait (urgency) on {n} days.", "{n} दिन रोक नहीं पाए (जल्दी जाना पड़ा)।"),
    "n_sleep_low": ("Sleep has been poor (average {a}/10).", "नींद खराब रही (औसत {a}/10)।"),
    "n_logged": (
        "You logged {n} of {of} days. Logging every day makes these notes more accurate.",
        "आपने {of} में से {n} दिन दर्ज किए। रोज़ दर्ज करने से ये नोट्स ज़्यादा सही होते हैं।",
    ),
    # notes under the report chart
    "l_high": (
        "{test}: latest {v} {unit} ({date}) is above the usual range ({low}–{high}).",
        "{test}: ताज़ा मान {v} {unit} ({date}) सामान्य सीमा ({low}–{high}) से ज़्यादा है।",
    ),
    "l_low": (
        "{test}: latest {v} {unit} ({date}) is below the usual range ({low}–{high}).",
        "{test}: ताज़ा मान {v} {unit} ({date}) सामान्य सीमा ({low}–{high}) से कम है।",
    ),
    "l_ok": (
        "{test}: latest {v} {unit} ({date}) is within the usual range.",
        "{test}: ताज़ा मान {v} {unit} ({date}) सामान्य सीमा में है।",
    ),
    "l_up": ("It went up from {p} ({pdate}).", "यह {p} ({pdate}) से बढ़ा है।"),
    "l_down": ("It went down from {p} ({pdate}).", "यह {p} ({pdate}) से घटा है।"),
    "lab_hb": ("Haemoglobin", "हीमोग्लोबिन"),
    "lab_crp": ("CRP", "सीआरपी (CRP)"),
    "lab_calprotectin": ("Faecal calprotectin", "मल कैलप्रोटेक्टिन"),
    "lab_esr": ("ESR", "ईएसआर (ESR)"),
    "lab_wbc": ("WBC (white cells)", "डब्ल्यूबीसी (सफ़ेद रक्त कोशिकाएँ)"),
    "lab_platelets": ("Platelets", "प्लेटलेट्स"),
    "lab_albumin": ("Albumin", "एल्ब्यूमिन"),
    "lab_ferritin": ("Ferritin", "फ़ेरिटिन"),
    "lab_vitd": ("Vitamin D", "विटामिन डी"),
    "lab_b12": ("Vitamin B12", "विटामिन बी12"),
    # ---------- diary history ----------
    "d_tab_today": ("📝 Today's entry", "📝 आज की एंट्री"),
    "d_tab_history": ("📅 My history", "📅 मेरा इतिहास"),
    "h_period": ("Period", "अवधि"),
    "h_custom": ("Choose dates", "तारीख़ें चुनें"),
    "h_dates": ("From – to", "कब से – कब तक"),
    "h_only": ("Only show days with", "सिर्फ़ ये दिन दिखाएँ"),
    "h_f_blood": ("Blood", "खून"),
    "h_f_fever": ("Fever", "बुखार"),
    "h_f_pain": ("Moderate pain or worse", "मध्यम या ज़्यादा दर्द"),
    "h_f_urgency": ("Urgency", "जल्दी जाना पड़ा"),
    "h_f_warning": ("A warning", "चेतावनी"),
    "h_search": ("Search what you wrote", "अपना लिखा हुआ खोजें"),
    "h_count": ("{n} days found", "{n} दिन मिले"),
    "h_none": ("No days match these filters.", "इन फ़िल्टर से कोई दिन नहीं मिला।"),
    "h_c_date": ("Date", "तारीख"),
    "h_c_stool": ("Toilet", "शौच"),
    "h_c_pain": ("Pain", "दर्द"),
    "h_c_blood": ("Blood", "खून"),
    "h_c_fever": ("Fever", "बुखार"),
    "h_c_urgency": ("Urgency", "जल्दी"),
    "h_c_sleep": ("Sleep", "नींद"),
    "h_c_mood": ("Mood", "मन"),
    "h_c_written": ("What you wrote", "आपने क्या लिखा"),
    "h_c_answers": ("Doctor questions", "डॉक्टर के सवाल"),
    "h_c_warning": ("Warning", "चेतावनी"),
    "h_w_soon": ("See doctor soon", "जल्द डॉक्टर"),
    "h_w_urgent": ("Urgent", "तुरंत"),
    "h_download": ("Download as CSV", "CSV डाउनलोड करें"),
    # ---------- find a doctor ----------
    "fd_title": ("Find a doctor near you", "अपने पास डॉक्टर खोजें"),
    "fd_specialty": ("Specialty", "विशेषज्ञता"),
    "sp_Gastroenterologist": ("Gastroenterologist", "पेट रोग विशेषज्ञ (गैस्ट्रोएंटेरोलॉजिस्ट)"),
    "sp_General Physician": ("General Physician", "जनरल फ़िज़िशियन"),
    "sp_Dietitian": ("Dietitian", "डाइटीशियन"),
    "fd_demo": ("Demo doctors, sorted by distance from your area.", "डेमो डॉक्टर, आपके इलाके से दूरी के हिसाब से।"),
    "fd_km": ("{km} km away, fee ₹{fee}", "{km} किमी दूर, फ़ीस ₹{fee}"),
    "fd_no_distance": ("Distance unavailable · fee ₹{fee}", "दूरी उपलब्ध नहीं · फ़ीस ₹{fee}"),
    "fd_choose": ("Choose", "चुनें"),
    "fd_book_with": ("Book with {name}", "{name} के साथ बुक करें"),
    "fd_no_slots": (
        "No free slots in the next few days. Try another doctor.",
        "अगले कुछ दिनों में कोई खाली समय नहीं। कोई और डॉक्टर चुनें।",
    ),
    "fd_date": ("Date", "तारीख"),
    "fd_time": ("Time", "समय"),
    "fd_share_head": ("What can this doctor see?", "यह डॉक्टर क्या देख सकेंगे?"),
    "fd_share_sym": ("Share my symptom diary", "मेरी लक्षण डायरी साझा करें"),
    "fd_sym_period": ("Symptoms from the last", "पिछले कितने समय के लक्षण"),
    "fd_docs_period": ("Reports & prescriptions from the last", "पिछले कितने समय की रिपोर्ट और पर्चे"),
    "fd_share_note": (
        'Only reports marked "Visible to my doctors" are shared. You can change your usual choice in My Appointments.',
        'सिर्फ़ वही रिपोर्ट साझा होंगी जिन पर "डॉक्टर देख सकते हैं" चालू है। अपनी आम पसंद "मेरी अपॉइंटमेंट" में बदल सकते हैं।',
    ),
    "fd_book": ("Book appointment", "अपॉइंटमेंट बुक करें"),
    "fd_booked": ("Booked with {name} on {date} at {time}.", "{name} के साथ {date} को {time} बजे बुक हो गया।"),
    "fd_sees_sym": (
        "Your symptom diary from the last {p} is shared with this doctor.",
        "पिछले {p} की आपकी लक्षण डायरी इस डॉक्टर के साथ साझा है।",
    ),
    "fd_sees_docs": (
        "Your reports & prescriptions from the last {p} are shared with this doctor.",
        "पिछले {p} की आपकी रिपोर्ट और पर्चे इस डॉक्टर के साथ साझा हैं।",
    ),
    "fd_sees_none": (
        "You chose not to share anything. You can still send the summary yourself below.",
        "आपने कुछ भी साझा नहीं किया। आप नीचे से सारांश खुद भेज सकते हैं।",
    ),
    "fd_summary": ("Summary", "सारांश"),
    "fd_summary_note": (
        "The summary is in English so any doctor can read it.",
        "सारांश अंग्रेज़ी में है ताकि कोई भी डॉक्टर इसे पढ़ सके।",
    ),
    "fd_whatsapp": ("Send on WhatsApp", "WhatsApp पर भेजें"),
    "fd_pdf": ("Download PDF", "PDF डाउनलोड करें"),
    "fd_email_to": ("Email the summary to", "सारांश इस ईमेल पर भेजें"),
    "fd_email": ("Email summary", "सारांश ईमेल करें"),
    "fd_email_sent": (
        "Email sent. It has a link to your summary that works for 7 days.",
        "ईमेल भेज दिया गया। इसमें आपके सारांश का लिंक है जो 7 दिन तक चलेगा।",
    ),
    "fd_open_mail": ("Open mail app", "मेल ऐप खोलें"),
    "fd_another": ("Book another appointment", "एक और अपॉइंटमेंट बुक करें"),
    # ---------- my appointments ----------
    "ap_title": ("My appointments", "मेरी अपॉइंटमेंट"),
    "ap_none": ("You haven't booked anything yet.", "आपने अभी कुछ बुक नहीं किया है।"),
    "ap_when": ("{date} at {time}", "{date}, {time} बजे"),
    "ap_sym": ("🔓 Symptom diary: last {p}", "🔓 लक्षण डायरी: पिछले {p}"),
    "ap_sym_no": ("🔒 Symptom diary: not shared", "🔒 लक्षण डायरी: साझा नहीं"),
    "ap_docs": ("🔓 Reports & prescriptions: last {p}", "🔓 रिपोर्ट और पर्चे: पिछले {p}"),
    "ap_docs_no": ("🔒 Reports & prescriptions: not shared", "🔒 रिपोर्ट और पर्चे: साझा नहीं"),
    "ap_defaults": ("How much history to share by default", "डिफ़ॉल्ट रूप से कितना पुराना इतिहास साझा करें"),
    "ap_defaults_sub": (
        "Used when you book a doctor. You can still change it for each booking.",
        "डॉक्टर बुक करते समय यही पहले से चुना रहेगा। हर बुकिंग में आप इसे बदल सकते हैं।",
    ),
    "ap_def_sym": ("Symptom diary", "लक्षण डायरी"),
    "ap_def_docs": ("Reports & prescriptions", "रिपोर्ट और पर्चे"),
    "ap_save": ("Save", "सेव करें"),
    "ap_saved": ("Saved.", "सेव हो गया।"),
    # ---------- reports & prescriptions ----------
    "rp_title": ("Reports & prescriptions", "रिपोर्ट और पर्चे"),
    "rp_sub": (
        "Keep all your lab reports, scans and prescriptions in one place. ChronUCare reads the text for you, "
        "and you choose which ones your doctors can see.",
        "अपनी सारी लैब रिपोर्ट, स्कैन और पर्चे एक जगह रखें। ChronUCare लिखावट पढ़ लेता है, और आप तय करते हैं कि डॉक्टर कौन-सी देख सकें।",
    ),
    "rp_add": ("Add a report or prescription", "रिपोर्ट या पर्चा जोड़ें"),
    "rp_file": ("Photo or PDF (max 10 MB)", "फ़ोटो या PDF (ज़्यादा से ज़्यादा 10 MB)"),
    "rp_type": ("Type", "प्रकार"),
    "k_prescription": ("💊 Prescription", "💊 पर्चा (प्रिस्क्रिप्शन)"),
    "k_report": ("🧪 Lab / test report", "🧪 लैब / जाँच रिपोर्ट"),
    "k_scan": ("🩻 Scan / imaging", "🩻 स्कैन / इमेजिंग"),
    "k_other": ("📄 Other", "📄 अन्य"),
    "rp_name": ("Name (optional)", "नाम (ज़रूरी नहीं)"),
    "rp_name_ph": ("e.g. CBC report, Dr Mehta prescription", "जैसे: CBC रिपोर्ट, डॉ. मेहता का पर्चा"),
    "rp_date": ("Date on document", "दस्तावेज़ पर तारीख"),
    "rp_share": (
        "Let my doctors see this (only doctors I book with and share my reports with)",
        "मेरे डॉक्टर इसे देख सकें (सिर्फ़ वे डॉक्टर जिनसे मैं बुक करूँ और रिपोर्ट साझा करूँ)",
    ),
    "rp_upload": ("Upload & read text", "अपलोड करें और पढ़ें"),
    "rp_choose": ("Choose a photo or PDF first.", "पहले फ़ोटो या PDF चुनें।"),
    "rp_reading": (
        "Reading your document… this can take a few seconds.",
        "आपका दस्तावेज़ पढ़ा जा रहा है… इसमें कुछ सेकंड लग सकते हैं।",
    ),
    "rp_ok": (
        'Saved "{title}". The text was read; you can check it below.',
        '"{title}" सेव हो गया। लिखावट पढ़ ली गई है; नीचे जाँच सकते हैं।',
    ),
    "rp_ok_values": ("Found {n} lab values. They now show in My Trends.", '{n} लैब मान मिले। अब ये "मेरी प्रगति" में दिखेंगे।'),
    "rp_empty": (
        'Saved "{title}", but no text could be read. A clearer, well-lit photo helps. You can still type '
        "the important details yourself below.",
        '"{title}" सेव हो गया, पर लिखावट पढ़ी नहीं जा सकी। साफ़, अच्छी रोशनी वाली फ़ोटो से मदद मिलती है। '
        "ज़रूरी बातें नीचे खुद लिख सकते हैं।",
    ),
    "rp_mine": ("My documents", "मेरे दस्तावेज़"),
    "rf_all": ("All", "सभी"),
    "rf_presc": ("Prescriptions", "पर्चे"),
    "rf_reports": ("Lab reports", "लैब रिपोर्ट"),
    "rf_scans": ("Scans", "स्कैन"),
    "rf_other": ("Other", "अन्य"),
    "rp_nothing": ("Nothing here yet. Upload a photo or PDF above.", "अभी यहाँ कुछ नहीं है। ऊपर फ़ोटो या PDF अपलोड करें।"),
    "rp_visible": ("Visible to my doctors", "डॉक्टर देख सकते हैं"),
    "rp_only_me": ("Only me", "सिर्फ़ मैं"),
    "rp_download": ("Download original", "मूल फ़ाइल डाउनलोड करें"),
    "rp_text": ("Text read from the document", "दस्तावेज़ से पढ़ी गई लिखावट"),
    "rp_no_text": ("No text could be read from this file.", "इस फ़ाइल से कोई लिखावट नहीं पढ़ी जा सकी।"),
    "rp_check": (
        "Read automatically, so it may have small mistakes. Always check with the original.",
        "अपने-आप पढ़ा गया है, इसलिए छोटी गलतियाँ हो सकती हैं। हमेशा मूल से मिलाएँ।",
    ),
    "rp_values": ("Lab values found", "मिले लैब मान"),
    "rp_fix": ("Fix the text (optional)", "लिखावट ठीक करें (ज़रूरी नहीं)"),
    "rp_name_l": ("Name", "नाम"),
    "rp_save": ("Save changes", "बदलाव सेव करें"),
    "rp_delete": ("Delete document", "दस्तावेज़ हटाएँ"),
    "rp_confirm": (
        "Delete this document for good? This can't be undone.",
        "यह दस्तावेज़ हमेशा के लिए हटाएँ? यह वापस नहीं होगा।",
    ),
    "rp_yes_delete": ("Yes, delete", "हाँ, हटाएँ"),
    "rp_keep": ("Keep it", "रहने दें"),
    # ---------- fitness ----------
    "fi_title": ("Fitness", "फ़िटनेस"),
    "lv_flare_t": ("Take it easy this week", "इस हफ़्ते आराम करें"),
    "lv_flare": (
        "Your recent diary shows a rough patch. Rest comes first. Gentle movement like breathing, stretching "
        "or a short slow walk is fine only if you feel up to it.",
        "आपकी हाल की डायरी में तकलीफ़ दिख रही है। पहले आराम ज़रूरी है। साँस के व्यायाम, हल्की स्ट्रेचिंग या "
        "थोड़ी धीमी सैर तभी करें जब मन हो।",
    ),
    "lv_mild_t": ("Light activity", "हल्की गतिविधि"),
    "lv_mild": (
        "You've had some symptoms lately. Keep moving gently: short walks, easy yoga and stretching. Skip "
        "anything that strains your tummy.",
        "हाल में कुछ लक्षण रहे हैं। धीरे-धीरे चलते-फिरते रहें: छोटी सैर, आसान योग और स्ट्रेचिंग। पेट पर ज़ोर डालने वाली चीज़ें न करें।",
    ),
    "lv_calm_t": ("Keep active", "सक्रिय रहें"),
    "lv_calm": (
        "Your recent days look calm. Regular moderate activity is a good habit. Aim for about 30 minutes on most days.",
        "हाल के दिन ठीक रहे हैं। नियमित, मध्यम व्यायाम अच्छी आदत है। ज़्यादातर दिनों में लगभग 30 मिनट का लक्ष्य रखें।",
    ),
    "lv_unknown_t": ("Start gently", "धीरे शुरू करें"),
    "lv_unknown": (
        "Add a few diary entries and the plan will adjust to how you're feeling. Until then, start with "
        "gentle activities.",
        "कुछ दिन डायरी भरें, फिर योजना आपकी हालत के हिसाब से बदलेगी। तब तक हल्के व्यायाम से शुरू करें।",
    ),
    "fi_active": ("Active this week", "इस हफ़्ते सक्रियता"),
    "fi_goal": ("This week's goal", "इस हफ़्ते का लक्ष्य"),
    "fi_sessions": ("Sessions this week", "इस हफ़्ते के सत्र"),
    "fi_min": ("{n} min", "{n} मिनट"),
    "fi_goal_note": (
        "Goal changes with how you're feeling. On rough days, resting is the right choice.",
        "लक्ष्य आपकी हालत के साथ बदलता है। तकलीफ़ वाले दिनों में आराम करना ही सही है।",
    ),
    "fi_suggested": ("Suggested for you", "आपके लिए सुझाव"),
    "fi_about": ("about {n} min", "लगभग {n} मिनट"),
    "fi_did": ("✓ I did this ({n} min)", "✓ मैंने यह किया ({n} मिनट)"),
    "fi_added": ("Nice! Added {n} min.", "बढ़िया! {n} मिनट जुड़ गए।"),
    "fi_other": ("Log something else", "कुछ और दर्ज करें"),
    "fi_what": ("What did you do?", "आपने क्या किया?"),
    "fi_what_ph": ("e.g. Dancing, gardening, stairs", "जैसे: नाचना, बागवानी, सीढ़ियाँ"),
    "fi_minutes": ("Minutes", "मिनट"),
    "fi_week": ("This week", "इस हफ़्ते"),
    "fi_safe": ("Stay safe", "सुरक्षित रहें"),
    "fi_s1": (
        "Stop and rest if you get tummy pain, dizziness or feel very tired.",
        "पेट दर्द, चक्कर या बहुत थकान हो तो रुककर आराम करें।",
    ),
    "fi_s2": (
        "Drink water before and after exercise, especially if you've had loose motions.",
        "व्यायाम से पहले और बाद में पानी पिएँ, ख़ासकर अगर दस्त हुए हों।",
    ),
    "fi_s3": (
        "If you see blood, have fever, or feel very unwell, rest and contact your doctor.",
        "खून दिखे, बुखार हो या तबियत बहुत खराब लगे, तो आराम करें और डॉक्टर से संपर्क करें।",
    ),
    "fi_s4": (
        "Had surgery, a stoma, a fistula, or are on high-dose steroids? Ask your doctor before heavy lifting or "
        "tummy exercises.",
        "सर्जरी हुई है, स्टोमा या फ़िस्टुला है, या ज़्यादा डोज़ की स्टेरॉयड ले रहे हैं? भारी वज़न उठाने या पेट के व्यायाम से पहले डॉक्टर से पूछें।",
    ),
    "fi_research": ("What the research says", "शोध क्या कहता है"),
    "fi_research_note": (
        "Quoted word for word from the research paper (in English).",
        "शोध पत्र से शब्दशः लिया गया (अंग्रेज़ी में)।",
    ),
    "fi_disclaimer": (
        "General wellness ideas, not physiotherapy or medical advice.",
        "सामान्य सेहत के सुझाव, फ़िज़ियोथेरेपी या चिकित्सा सलाह नहीं।",
    ),
    "ex_breathing": ("Belly breathing", "पेट से साँस लेना"),
    "ex_breathing_why": (
        "Calms the body and can ease stress and cramping.",
        "शरीर को शांत करता है और तनाव व मरोड़ कम कर सकता है।",
    ),
    "ex_breathing_1": ("Sit or lie down comfortably, one hand on your belly.", "आराम से बैठें या लेटें, एक हाथ पेट पर रखें।"),
    "ex_breathing_2": (
        "Breathe in slowly through your nose for 4 counts and feel the belly rise.",
        "नाक से 4 गिनती तक धीरे साँस लें और पेट को ऊपर उठता महसूस करें।",
    ),
    "ex_breathing_3": (
        "Breathe out through your mouth for 6 counts. Repeat for 5 minutes.",
        "मुँह से 6 गिनती तक साँस छोड़ें। 5 मिनट तक दोहराएँ।",
    ),
    "ex_stretch": ("Gentle stretching", "हल्की स्ट्रेचिंग"),
    "ex_stretch_why": ("Loosens stiff joints and back without strain.", "बिना ज़ोर डाले अकड़े जोड़ों और पीठ को ढीला करता है।"),
    "ex_stretch_1": ("Neck rolls and shoulder circles, 5 each way.", "गर्दन और कंधे गोल घुमाएँ, हर दिशा में 5 बार।"),
    "ex_stretch_2": (
        "Seated forward bend: reach toward your toes, hold 20 seconds, 3 times.",
        "बैठकर आगे झुकें: पंजों की ओर हाथ बढ़ाएँ, 20 सेकंड रुकें, 3 बार।",
    ),
    "ex_stretch_3": (
        "Gentle side stretch with arms overhead, 3 times each side.",
        "हाथ ऊपर करके धीरे से बगल में झुकें, हर तरफ़ 3 बार।",
    ),
    "ex_slow_walk": ("Short slow walk", "थोड़ी धीमी सैर"),
    "ex_slow_walk_why": ("Keeps you moving without tiring you out.", "बिना थकाए आपको चलता-फिरता रखती है।"),
    "ex_slow_walk_1": (
        "Walk at an easy, talking pace, at home or close by.",
        "आराम से, बात करते हुए चलने की रफ़्तार से, घर में या पास में चलें।",
    ),
    "ex_slow_walk_2": ("Stay near a toilet if you need to.", "ज़रूरत हो तो शौचालय के पास ही रहें।"),
    "ex_slow_walk_3": ("Stop and rest whenever you want.", "जब चाहें रुककर आराम करें।"),
    "ex_walk": ("Brisk walk", "तेज़ सैर"),
    "ex_walk_why": ("Easy, free and good for mood, energy and bones.", "आसान, मुफ़्त, और मन, ऊर्जा व हड्डियों के लिए अच्छी।"),
    "ex_walk_1": ("Start with 5 minutes at an easy pace.", "5 मिनट आराम की रफ़्तार से शुरू करें।"),
    "ex_walk_2": (
        "Walk briskly for 20 minutes. You can talk but not sing.",
        "20 मिनट तेज़ चलें: इतना कि बात कर सकें पर गा न सकें।",
    ),
    "ex_walk_3": ("Slow down for the last 5 minutes.", "आख़िरी 5 मिनट धीमे चलें।"),
    "ex_yoga": ("Easy yoga", "आसान योग"),
    "ex_yoga_why": ("Helps flexibility, relaxation and sleep.", "लचीलेपन, आराम और नींद में मदद करता है।"),
    "ex_yoga_1": (
        "Try cat-cow, child's pose and seated twists. Move slowly.",
        "मार्जरी आसन (कैट-काउ), बालासन और बैठकर हल्का मरोड़ करें। धीरे-धीरे करें।",
    ),
    "ex_yoga_2": ("Avoid poses that press hard on your tummy.", "पेट पर ज़्यादा दबाव डालने वाले आसन न करें।"),
    "ex_yoga_3": ("Finish with 5 minutes lying down and breathing slowly.", "आख़िर में 5 मिनट लेटकर धीरे साँस लें।"),
    "ex_strength": ("Light strength", "हल्के ताक़त वाले व्यायाम"),
    "ex_strength_why": (
        "Keeps muscles and bones strong. Steroids and low vitamin D can weaken them.",
        "मांसपेशियों और हड्डियों को मज़बूत रखता है। स्टेरॉयड और विटामिन डी की कमी इन्हें कमज़ोर कर सकते हैं।",
    ),
    "ex_strength_1": (
        "Wall push-ups, sit-to-stand from a chair, and calf raises.",
        "दीवार से पुश-अप, कुर्सी से उठना-बैठना, और एड़ियाँ उठाना।",
    ),
    "ex_strength_2": ("2 rounds of 10 each, resting in between.", "हर एक के 10-10 के 2 राउंड, बीच में आराम।"),
    "ex_strength_3": ("Do this 2 times a week, not on back-to-back days.", "हफ़्ते में 2 बार करें, लगातार दो दिन नहीं।"),
    "ex_cycle_swim": ("Cycling or swimming", "साइकिल चलाना या तैरना"),
    "ex_cycle_swim_why": ("Gentle on the joints and good for stamina.", "जोड़ों पर हल्का और दमखम के लिए अच्छा।"),
    "ex_cycle_swim_1": ("Keep a steady, comfortable pace.", "एक जैसी, आरामदायक रफ़्तार रखें।"),
    "ex_cycle_swim_2": ("Build up slowly, starting with 15 minutes.", "15 मिनट से शुरू करके धीरे-धीरे बढ़ाएँ।"),
    "ex_cycle_swim_3": ("Drink water before and after.", "पहले और बाद में पानी पिएँ।"),
    # ---------- help chat ----------
    "hb_button": ("💬 Help", "💬 मदद"),
    "hb_title": ("Need help finding something?", "कुछ ढूँढने में मदद चाहिए?"),
    "hb_sub": (
        "I help you use ChronUCare. I can't answer medical questions.",
        "मैं ChronUCare इस्तेमाल करने में मदद करता हूँ। चिकित्सा से जुड़े सवालों के जवाब नहीं दे सकता।",
    ),
    "hb_ph": ("e.g. where do I upload reports?", "जैसे: रिपोर्ट कहाँ अपलोड करूँ?"),
    "hb_send": ("Send", "भेजें"),
    "hb_go_home": ("Go home", "होम पर जाएँ"),
    "hb_crisis": (
        "I'm really sorry you're feeling this way. Please talk to someone right now: Tele MANAS 14416 or "
        "1-800-891-4416 (free, 24×7). If you're in immediate danger, call 112.",
        "मुझे बहुत दुख है कि आप ऐसा महसूस कर रहे हैं। कृपया अभी किसी से बात करें: टेली मानस 14416 या "
        "1-800-891-4416 (मुफ़्त, 24×7)। अगर आप तुरंत ख़तरे में हैं, तो 112 पर कॉल करें।",
    ),
    "hb_hi": (
        "Hi! I can help you find your way around ChronUCare. What would you like to do?",
        "नमस्ते! मैं ChronUCare में रास्ता ढूँढने में आपकी मदद कर सकता हूँ। आप क्या करना चाहेंगे?",
    ),
    "hb_thanks": ("You're welcome! Ask me any time.", "आपका स्वागत है! कभी भी पूछें।"),
    "hb_reports": (
        "Open **Reports & Prescriptions** from the home page. Choose a photo or PDF, pick the type "
        "(prescription, lab report, scan) and press **Upload & read text**. ChronUCare reads the text for "
        "you, and lab values show up in My Trends. You can fix the text, rename, delete, or turn *Visible "
        "to my doctors* on or off.",
        "होम पेज से **रिपोर्ट और पर्चे** खोलें। फ़ोटो या PDF चुनें, प्रकार चुनें (पर्चा, लैब रिपोर्ट, स्कैन) "
        'और **अपलोड करें और पढ़ें** दबाएँ। ChronUCare लिखावट पढ़ लेता है, और लैब मान "मेरी प्रगति" में '
        "दिखते हैं। आप लिखावट ठीक कर सकते हैं, नाम बदल सकते हैं, हटा सकते हैं, या *डॉक्टर देख सकते हैं* "
        "चालू/बंद कर सकते हैं।",
    ),
    "hb_fitness": (
        "Open **Fitness** from the home page. It suggests gentle exercises based on how your recent diary "
        "days went, and you can tap **I did this** to track your minutes for the week.",
        "होम पेज से **फ़िटनेस** खोलें। यह आपकी हाल की डायरी के हिसाब से हल्के व्यायाम सुझाता है, और "
        "**मैंने यह किया** दबाकर आप हफ़्ते के मिनट दर्ज कर सकते हैं।",
    ),
    "hb_diary": (
        "Open **Symptom Diary** from the home page. Write how your day was in your own words, press "
        "**Preview**, check the boxes, then **Confirm & save**. Your past days are in the **My history** "
        "tab, with filters.",
        "होम पेज से **लक्षण डायरी** खोलें। अपने शब्दों में लिखें कि दिन कैसा रहा, **पहले देखें** दबाएँ, खाने "
        "जाँचें, फिर **पुष्टि करें और सेव करें**। पुराने दिन **मेरा इतिहास** टैब में फ़िल्टर के साथ हैं।",
    ),
    "hb_trends": (
        "Open **My Trends** to see your symptoms and your lab report values over time, with simple notes "
        "under each chart explaining what's high or changing.",
        "**मेरी प्रगति** खोलें: समय के साथ आपके लक्षण और लैब रिपोर्ट के मान, और हर चार्ट के नीचे आसान नोट्स "
        "कि क्या ज़्यादा है या बदल रहा है।",
    ),
    "hb_appts": (
        "Open **My Appointments** to see your bookings and what each doctor can see. You can also set how "
        "much history to share by default. (Cancelling isn't available yet.)",
        "**मेरी अपॉइंटमेंट** खोलें: आपकी बुकिंग और हर डॉक्टर क्या देख सकते हैं। आप यह भी तय कर सकते हैं कि "
        "डिफ़ॉल्ट रूप से कितना इतिहास साझा हो। (रद्द करने की सुविधा अभी नहीं है।)",
    ),
    "hb_doctor": (
        "Open **Find a Doctor**. Pick a specialty, choose a doctor, a date and a time. Then choose what the "
        "doctor can see (3 months of symptoms and 6 months of reports by default) and press **Book "
        "appointment**.",
        "**डॉक्टर खोजें** खोलें। विशेषज्ञता, डॉक्टर, तारीख और समय चुनें। फिर तय करें कि डॉक्टर क्या देख "
        "सकें (डिफ़ॉल्ट: 3 महीने के लक्षण और 6 महीने की रिपोर्ट) और **अपॉइंटमेंट बुक करें** दबाएँ।",
    ),
    "hb_privacy": (
        "Your diary and documents are private. A doctor only sees them if you book with them and choose to "
        "share, and only for the period you pick. Reports are shared only if *Visible to my doctors* is on.",
        "आपकी डायरी और दस्तावेज़ निजी हैं। डॉक्टर इन्हें तभी देख सकते हैं जब आप उनसे बुक करें और साझा करना "
        "चुनें, और सिर्फ़ आपकी चुनी अवधि तक। रिपोर्ट तभी साझा होंगी जब *डॉक्टर देख सकते हैं* चालू हो।",
    ),
    "hb_logout": ("Press **Log out** at the top right of any page.", "किसी भी पेज पर ऊपर दाईं ओर **लॉग आउट** दबाएँ।"),
    "hb_password": (
        "Patients and doctors each have their own sign-in page. If you can't sign in, check your username "
        "and password. (Changing your password isn't available in this demo.)",
        "मरीज़ों और डॉक्टरों के साइन-इन पेज अलग हैं। साइन इन न हो, तो यूज़रनेम और पासवर्ड जाँचें। (इस डेमो "
        "में पासवर्ड बदलने की सुविधा नहीं है।)",
    ),
    "hb_home": (
        "Press **← Back to home** at the top of any page, or tap a card on the home page.",
        "किसी भी पेज पर ऊपर **← होम पर वापस** दबाएँ, या होम पेज पर कोई कार्ड चुनें।",
    ),
    "hb_medical": (
        "I can only help with using the app. For health or medicine questions, please ask your doctor. "
        "You can book one in **Find a Doctor**.",
        "मैं सिर्फ़ ऐप इस्तेमाल करने में मदद कर सकता हूँ। सेहत या दवा के सवाल अपने डॉक्टर से पूछें। आप **डॉक्टर खोजें** में डॉक्टर बुक कर सकते हैं।",
    ),
    "hb_unknown_p": (
        "Sorry, I didn't get that. I can help with: diary and history, trends, finding a doctor, "
        "appointments, reports & prescriptions, fitness, sharing and privacy.",
        "माफ़ कीजिए, मैं समझ नहीं पाया। मैं इनमें मदद कर सकता हूँ: डायरी और इतिहास, प्रगति, डॉक्टर खोजना, "
        "अपॉइंटमेंट, रिपोर्ट और पर्चे, फ़िटनेस, साझा करना और प्राइवेसी।",
    ),
    "hb_unknown_d": (
        "Sorry, I didn't get that. I can help with: appointments, patient summaries, shared reports and "
        "the research library.",
        "माफ़ कीजिए, मैं समझ नहीं पाया। मैं इनमें मदद कर सकता हूँ: अपॉइंटमेंट, मरीज़ों के सारांश, साझा रिपोर्ट और शोध पुस्तकालय।",
    ),
    "hb_d_reports": (
        "Open **Appointments & Patients** and pick a booking. If the patient shared their reports, they "
        "appear there with the text read from them and a chart of lab values.",
        "**अपॉइंटमेंट और मरीज़** खोलें और कोई बुकिंग चुनें। अगर मरीज़ ने रिपोर्ट साझा की हैं, तो वे वहाँ "
        "पढ़ी गई लिखावट और लैब मानों के चार्ट के साथ दिखेंगी।",
    ),
    "hb_d_appts": (
        "Open **Upcoming appointments** to see your schedule as a table. Click a patient to open their file: "
        "summary, symptoms, reports, medicines and past visits, for the period they chose to share.",
        "**अपॉइंटमेंट और मरीज़** खोलें। कोई बुकिंग चुनें और मरीज़ की चुनी अवधि का सारांश, चार्ट और डायरी देखें।",
    ),
    "hb_d_research": (
        "Open **Research Library** to search the IBD papers and guidelines loaded into ChronUCare.",
        "ChronUCare में लोड किए गए IBD शोध पत्र और दिशानिर्देश खोजने के लिए **शोध पुस्तकालय** खोलें।",
    ),
    "c_d_appts": ("Appointments & Patients", "अपॉइंटमेंट और मरीज़"),
    "c_d_research": ("Research Library", "शोध पुस्तकालय"),
    # starter questions in the help chat (hb_sd* are the doctor ones)
    "hb_s1": ("How do I upload a prescription?", "पर्चा कैसे अपलोड करूँ?"),
    "hb_s2": ("How do I book a doctor?", "डॉक्टर कैसे बुक करूँ?"),
    "hb_s3": ("Who can see my data?", "मेरी जानकारी कौन देख सकता है?"),
    "hb_s4": ("Where is my symptom history?", "मेरे लक्षणों का इतिहास कहाँ है?"),
    "hb_sd1": ("Where are my appointments?", "मेरी अपॉइंटमेंट कहाँ हैं?"),
    "hb_sd2": ("Where are patient reports?", "मरीज़ों की रिपोर्ट कहाँ हैं?"),
    "hb_sd3": ("How do I log out?", "लॉग आउट कैसे करूँ?"),
    # ---------- round 3: tabs, booking steps, reasons, medicines ----------
    "tt_symptoms": ("📈 Symptoms", "📈 लक्षण"),
    "tt_reports": ("🧪 Reports", "🧪 रिपोर्ट"),
    "fd_back": ("← Back to doctors", "← डॉक्टरों की सूची पर वापस"),
    "fd_step": (
        "Choose a time, tell the doctor why you're coming, and what they can see.",
        "समय चुनें, डॉक्टर को मिलने का कारण बताएँ, और तय करें कि वे क्या देख सकें।",
    ),
    "fd_pick_date": ("Pick a date (up to 1 month ahead)", "तारीख चुनें (1 महीने आगे तक)"),
    "fd_no_slots_day": (
        "No free times on this day. Please pick another date.",
        "इस दिन कोई खाली समय नहीं। कृपया दूसरी तारीख चुनें।",
    ),
    "fd_closed": ("The clinic is closed on Sundays.", "रविवार को क्लिनिक बंद रहता है।"),
    "fd_reason": ("Reason for visit", "मिलने का कारण"),
    "fd_reason_ph": ("e.g. more loose motions and blood since last week", "जैसे: पिछले हफ़्ते से दस्त और खून ज़्यादा"),
    "fd_reason_quick": ("Or pick one", "या इनमें से चुनें"),
    "fd_reason_needed": ("Please write or pick a reason for the visit.", "कृपया मिलने का कारण लिखें या चुनें।"),
    "rs_flare": ("Symptoms getting worse", "लक्षण बढ़ रहे हैं"),
    "rs_followup": ("Routine follow-up", "नियमित जाँच (फ़ॉलो-अप)"),
    "rs_reports": ("Show test reports", "जाँच रिपोर्ट दिखानी है"),
    "rs_medicine": ("Medicine review", "दवा की समीक्षा"),
    "rs_new": ("New problem", "नई समस्या"),
    "d_tab_manual": ("✋ Fill in yourself", "✋ खुद भरें"),
    "d_tab_write": ("✍️ Write it", "✍️ लिखकर बताएँ"),
    "d_manual_sub": (
        "Fill in the boxes for your day. Nothing is saved until you press save.",
        "अपने दिन के खाने भरें। सेव दबाने तक कुछ सेव नहीं होगा।",
    ),
    "d_write_sub": (
        "Write your day in your own words and press Save: ChronUCare fills in all the boxes for you. "
        "Press Preview first if you want to check them.",
        'अपने शब्दों में दिन लिखें और सेव दबाएँ: ChronUCare सारे खाने खुद भर देगा। पहले जाँचना हो तो "पहले देखें" दबाएँ।',
    ),
    "d_save_direct": ("💾 Save", "💾 सेव करें"),
    "d_saved_as": ("Saved. This is what I filled in from your words:", "सेव हो गया। आपके शब्दों से मैंने यह भरा:"),
    "d_not_mentioned": ("not mentioned", "नहीं लिखा"),
    "d_not_saved": (
        'I couldn\'t understand this, so nothing was saved. Try writing it another way, or use "Fill in yourself".',
        'मैं इसे समझ नहीं पाया, इसलिए कुछ सेव नहीं हुआ। दूसरे तरीके से लिखें, या "खुद भरें" इस्तेमाल करें।',
    ),
    "d_edit_hint": (
        "Something wrong? Press Preview, fix it, and save again.",
        'कुछ गलत है? "पहले देखें" दबाएँ, ठीक करें और फिर से सेव करें।',
    ),
    "ap_upcoming": ("📅 Upcoming", "📅 आने वाली"),
    "ap_past": ("🕘 Past (last 6 months)", "🕘 पिछली (पिछले 6 महीने)"),
    "ap_settings": ("⚙️ Sharing settings", "⚙️ साझा करने की सेटिंग"),
    "ap_log": ("Who has looked at my data", "मेरा डेटा किसने देखा"),
    "ap_log_sub": (
        "Every time a doctor or receptionist opens your shared diary, reports or appointment, or someone opens a "
        "summary you emailed, it shows up here. Times are in IST.",
        "जब भी कोई डॉक्टर या रिसेप्शनिस्ट आपकी साझा डायरी, रिपोर्ट या अपॉइंटमेंट खोलता है, या कोई आपका ईमेल किया "
        "सारांश खोलता है, वह यहाँ दिखता है। समय IST में है।",
    ),
    "ap_log_none": ("Nobody has looked at your data yet.", "अभी तक किसी ने आपका डेटा नहीं देखा।"),
    "ap_log_when": ("When", "कब"),
    "ap_log_who": ("Who", "किसने"),
    "ap_log_what": ("What", "क्या"),
    "ap_log_role_doctor": ("Doctor", "डॉक्टर"),
    "ap_log_role_receptionist": ("Receptionist", "रिसेप्शनिस्ट"),
    "ap_log_role_link": ("Emailed link", "ईमेल किया लिंक"),
    "ap_reason": ("Reason: {r}", "कारण: {r}"),
    "ap_no_reason": ("No reason given", "कारण नहीं लिखा"),
    "ap_none_upcoming": ("No upcoming appointments.", "कोई आने वाली अपॉइंटमेंट नहीं।"),
    "ap_none_past": ("No visits in the last 6 months.", "पिछले 6 महीनों में कोई मुलाक़ात नहीं।"),
    "ap_visited": ("✔ Visited", "✔ मिल चुके"),
    "c_meds": ("My Medicines", "मेरी दवाइयाँ"),
    "c_meds_d": (
        "Your medicine times and a daily checklist, with reminders on your phone.",
        "दवा का समय और रोज़ की चेकलिस्ट, फ़ोन पर रिमाइंडर के साथ।",
    ),
    "badge_meds_due": ("{n} left today", "आज {n} बाकी"),
    "badge_meds_done": ("All taken today ✓", "आज की सब ले लीं ✓"),
    "meds_due_banner": ("💊 Time for: {list}", "💊 अभी लेनी हैं: {list}"),
    "meds_open": ("Open checklist", "चेकलिस्ट खोलें"),
    "md_title": ("My medicines", "मेरी दवाइयाँ"),
    "md_tab_today": ("✅ Today's checklist", "✅ आज की चेकलिस्ट"),
    "md_tab_list": ("💊 My medicines", "💊 मेरी दवाइयाँ"),
    "md_tab_add": ("➕ Add", "➕ जोड़ें"),
    "slot_morning": ("Morning (8 am)", "सुबह (8 बजे)"),
    "slot_afternoon": ("Afternoon (2 pm)", "दोपहर (2 बजे)"),
    "slot_evening": ("Evening (6 pm)", "शाम (6 बजे)"),
    "slot_night": ("Night (9 pm)", "रात (9 बजे)"),
    "md_food_after": ("after food", "खाने के बाद"),
    "md_food_before": ("before food", "खाने से पहले"),
    "md_food_any": ("Any time", "कभी भी"),
    "md_none_today": ("No medicines due today.", "आज कोई दवा नहीं लेनी है।"),
    "md_no_meds": (
        "No medicines yet. Add them from a prescription or by hand in the Add tab.",
        'अभी कोई दवा नहीं जोड़ी गई। "जोड़ें" टैब में पर्चे से या खुद जोड़ें।',
    ),
    "md_overdue": ("late", "देर हो गई"),
    "md_progress": ("{done} of {total} taken today", "आज {total} में से {done} ले लीं"),
    "md_adherence": ("Last 7 days: {taken} of {due} doses taken", "पिछले 7 दिन: {due} में से {taken} खुराक लीं"),
    "md_reminders": ("📅 Reminders on your phone", "📅 फ़ोन पर रिमाइंडर"),
    "md_reminders_sub": (
        "Download this file and open it on your phone. It adds your medicine times to your calendar "
        "with an alarm, every day, even when ChronUCare is closed. Download it again after you "
        "change your medicines.",
        "यह फ़ाइल डाउनलोड करके फ़ोन पर खोलें। यह आपकी दवा का समय कैलेंडर में अलार्म के साथ जोड़ देगी, "
        "रोज़, ChronUCare बंद होने पर भी। दवाइयाँ बदलने के बाद इसे फिर से डाउनलोड करें।",
    ),
    "md_download_ics": ("Download reminders for my calendar", "कैलेंडर के लिए रिमाइंडर डाउनलोड करें"),
    "md_from_rx": ("Add from a prescription", "पर्चे से जोड़ें"),
    "md_pick_rx": ("Prescription", "पर्चा"),
    "md_no_rx": (
        "No prescriptions uploaded yet. Upload one in Reports & Prescriptions.",
        'अभी कोई पर्चा अपलोड नहीं हुआ। "रिपोर्ट और पर्चे" में अपलोड करें।',
    ),
    "md_found": (
        "Medicines I found. Check each one carefully against your prescription before adding.",
        "ये दवाइयाँ मिलीं। जोड़ने से पहले हर एक को अपने पर्चे से ध्यान से मिलाएँ।",
    ),
    "md_none_found": (
        "I couldn't find medicine lines in this prescription. Add them by hand below.",
        "इस पर्चे में दवा की लाइनें नहीं मिलीं। नीचे खुद जोड़ें।",
    ),
    "md_by_hand": ("Add by hand", "खुद जोड़ें"),
    "md_name": ("Medicine name", "दवा का नाम"),
    "md_dose": ("Strength", "मात्रा (स्ट्रेंथ)"),
    "md_times": ("When to take", "कब लेनी है"),
    "md_freq": ("How often", "कितनी बार"),
    "md_daily": ("Every day", "रोज़"),
    "md_weekly": ("Once a week", "हफ़्ते में एक बार"),
    "md_weekday": ("Day of the week", "हफ़्ते का दिन"),
    "md_food": ("With food", "खाने के साथ"),
    "md_start": ("Start date", "शुरू करने की तारीख"),
    "md_days": ("Course length in days (0 = no end)", "कोर्स कितने दिन (0 = कोई अंत नहीं)"),
    "md_add": ("Add to my medicines", "मेरी दवाइयों में जोड़ें"),
    "md_add_selected": ("Add the ticked medicines", "टिक की हुई दवाइयाँ जोड़ें"),
    "md_include": ("Add this one", "इसे जोड़ें"),
    "md_added": ("Added {n}. You'll see them in today's checklist.", "{n} जोड़ी गईं। ये आज की चेकलिस्ट में दिखेंगी।"),
    "md_from_line": ("On the prescription: {line}", "पर्चे में: {line}"),
    "md_stop": ("Stop", "बंद करें"),
    "md_restart": ("Start again", "फिर शुरू करें"),
    "md_delete": ("Delete", "हटाएँ"),
    "md_stopped": ("Stopped", "बंद"),
    "md_until": ("until {d}", "{d} तक"),
    "md_disclaimer": (
        "Always follow your doctor's prescription. Don't start, stop or change a medicine without asking your doctor.",
        "हमेशा डॉक्टर के पर्चे के अनुसार चलें। डॉक्टर से पूछे बिना कोई दवा शुरू, बंद या बदलें नहीं।",
    ),
    "wd_0": ("Monday", "सोमवार"),
    "wd_1": ("Tuesday", "मंगलवार"),
    "wd_2": ("Wednesday", "बुधवार"),
    "wd_3": ("Thursday", "गुरुवार"),
    "wd_4": ("Friday", "शुक्रवार"),
    "wd_5": ("Saturday", "शनिवार"),
    "wd_6": ("Sunday", "रविवार"),
    "rp_meds_found": (
        "Found {n} medicines in this prescription. Add them to My Medicines for a daily checklist and reminders.",
        'इस पर्चे में {n} दवाइयाँ मिलीं। रोज़ की चेकलिस्ट और रिमाइंडर के लिए इन्हें "मेरी दवाइयाँ" में जोड़ें।',
    ),
    "rp_meds_go": ("💊 Set up reminders", "💊 रिमाइंडर सेट करें"),
    "hb_meds": (
        "Open **My Medicines**. Add medicines from a prescription (ChronUCare reads them, you check them) or "
        "by hand. Tick them off every day in **Today's checklist**, and download the calendar file once so "
        "your phone reminds you.",
        "**मेरी दवाइयाँ** खोलें। पर्चे से दवाइयाँ जोड़ें (ChronUCare पढ़ता है, आप जाँचें) या खुद जोड़ें। रोज़ "
        "**आज की चेकलिस्ट** में टिक करें, और एक बार कैलेंडर फ़ाइल डाउनलोड करें ताकि फ़ोन याद दिलाए।",
    ),
    "hb_d_history": (
        "Open **Patient history** to see everyone you've seen in the last year, with their last visit and "
        "reason. Click a patient to open their file.",
        "पिछले एक साल में देखे गए सभी मरीज़, उनकी आख़िरी मुलाक़ात और कारण देखने के लिए **मरीज़ों का इतिहास** "
        "खोलें। फ़ाइल खोलने के लिए किसी मरीज़ पर क्लिक करें।",
    ),
    "c_d_history": ("Patient history", "मरीज़ों का इतिहास"),
}
