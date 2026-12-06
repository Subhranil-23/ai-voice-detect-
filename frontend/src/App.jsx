import React, { useRef, useState } from 'react';
import humanProfile from './human-profile-outline.svg';
import UsersHistory from './UsersHistory';
import VoiceComparison from './VoiceComparison';

const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || '').replace(/\/+$/, '');
const apiUrl = (path) => `${API_BASE_URL}${path}`;
const apiFetch = (path, options) => {
  if (import.meta.env.PROD && !API_BASE_URL) {
    return Promise.reject(new Error('The backend is not deployed yet. This feature will be available when the API is configured.'));
  }
  return fetch(apiUrl(path), options);
};

const countries = [
  'Afghanistan', 'Albania', 'Algeria', 'Andorra', 'Angola', 'Antigua and Barbuda', 'Argentina', 'Armenia', 'Australia', 'Austria',
  'Azerbaijan', 'Bahamas', 'Bahrain', 'Bangladesh', 'Barbados', 'Belarus', 'Belgium', 'Belize', 'Benin', 'Bhutan',
  'Bolivia', 'Bosnia and Herzegovina', 'Botswana', 'Brazil', 'Brunei', 'Bulgaria', 'Burkina Faso', 'Burundi', 'Cabo Verde', 'Cambodia',
  'Cameroon', 'Canada', 'Central African Republic', 'Chad', 'Chile', 'China', 'Colombia', 'Comoros', 'Congo', 'Costa Rica',
  'Croatia', 'Cuba', 'Cyprus', 'Czechia', 'Denmark', 'Djibouti', 'Dominica', 'Dominican Republic', 'Ecuador', 'Egypt',
  'El Salvador', 'Equatorial Guinea', 'Eritrea', 'Estonia', 'Eswatini', 'Ethiopia', 'Fiji', 'Finland', 'France', 'Gabon',
  'Gambia', 'Georgia', 'Germany', 'Ghana', 'Greece', 'Grenada', 'Guatemala', 'Guinea', 'Guinea-Bissau', 'Guyana',
  'Haiti', 'Honduras', 'Hungary', 'Iceland', 'India', 'Indonesia', 'Iran', 'Iraq', 'Ireland', 'Israel',
  'Italy', 'Jamaica', 'Japan', 'Jordan', 'Kazakhstan', 'Kenya', 'Kiribati', 'Kuwait', 'Kyrgyzstan', 'Laos',
  'Latvia', 'Lebanon', 'Lesotho', 'Liberia', 'Libya', 'Liechtenstein', 'Lithuania', 'Luxembourg', 'Madagascar', 'Malawi',
  'Malaysia', 'Maldives', 'Mali', 'Malta', 'Marshall Islands', 'Mauritania', 'Mauritius', 'Mexico', 'Micronesia', 'Moldova',
  'Monaco', 'Mongolia', 'Montenegro', 'Morocco', 'Mozambique', 'Myanmar', 'Namibia', 'Nauru', 'Nepal', 'Netherlands',
  'New Zealand', 'Nicaragua', 'Niger', 'Nigeria', 'North Korea', 'North Macedonia', 'Norway', 'Oman', 'Pakistan', 'Palau',
  'Palestine', 'Panama', 'Papua New Guinea', 'Paraguay', 'Peru', 'Philippines', 'Poland', 'Portugal', 'Qatar', 'Romania',
  'Russia', 'Rwanda', 'Saint Kitts and Nevis', 'Saint Lucia', 'Saint Vincent and the Grenadines', 'Samoa', 'San Marino', 'Sao Tome and Principe', 'Saudi Arabia', 'Senegal',
  'Serbia', 'Seychelles', 'Sierra Leone', 'Singapore', 'Slovakia', 'Slovenia', 'Solomon Islands', 'Somalia', 'South Africa', 'South Korea',
  'South Sudan', 'Spain', 'Sri Lanka', 'Sudan', 'Suriname', 'Sweden', 'Switzerland', 'Syria', 'Taiwan', 'Tajikistan',
  'Tanzania', 'Thailand', 'Timor-Leste', 'Togo', 'Tonga', 'Trinidad and Tobago', 'Tunisia', 'Turkey', 'Turkmenistan', 'Tuvalu',
  'Uganda', 'Ukraine', 'United Arab Emirates', 'United Kingdom', 'United States', 'Uruguay', 'Uzbekistan', 'Vanuatu', 'Vatican City', 'Venezuela',
  'Vietnam', 'Yemen', 'Zambia', 'Zimbabwe'
];

const countryDialCodes = {
  Afghanistan: '+93', Albania: '+355', Algeria: '+213', Andorra: '+376', Angola: '+244', 'Antigua and Barbuda': '+1-268', Argentina: '+54', Armenia: '+374', Australia: '+61', Austria: '+43',
  Azerbaijan: '+994', Bahamas: '+1-242', Bahrain: '+973', Bangladesh: '+880', Barbados: '+1-246', Belarus: '+375', Belgium: '+32', Belize: '+501', Benin: '+229', Bhutan: '+975',
  Bolivia: '+591', 'Bosnia and Herzegovina': '+387', Botswana: '+267', Brazil: '+55', Brunei: '+673', Bulgaria: '+359', 'Burkina Faso': '+226', Burundi: '+257', 'Cabo Verde': '+238', Cambodia: '+855',
  Cameroon: '+237', Canada: '+1', 'Central African Republic': '+236', Chad: '+235', Chile: '+56', China: '+86', Colombia: '+57', Comoros: '+269', Congo: '+242', 'Costa Rica': '+506',
  Croatia: '+385', Cuba: '+53', Cyprus: '+357', Czechia: '+420', Denmark: '+45', Djibouti: '+253', Dominica: '+1-767', 'Dominican Republic': '+1-809', Ecuador: '+593', Egypt: '+20',
  'El Salvador': '+503', 'Equatorial Guinea': '+240', Eritrea: '+291', Estonia: '+372', Eswatini: '+268', Ethiopia: '+251', Fiji: '+679', Finland: '+358', France: '+33', Gabon: '+241',
  Gambia: '+220', Georgia: '+995', Germany: '+49', Ghana: '+233', Greece: '+30', Grenada: '+1-473', Guatemala: '+502', Guinea: '+224', 'Guinea-Bissau': '+245', Guyana: '+592',
  Haiti: '+509', Honduras: '+504', Hungary: '+36', Iceland: '+354', India: '+91', Indonesia: '+62', Iran: '+98', Iraq: '+964', Ireland: '+353', Israel: '+972',
  Italy: '+39', Jamaica: '+1-876', Japan: '+81', Jordan: '+962', Kazakhstan: '+7', Kenya: '+254', Kiribati: '+686', Kuwait: '+965', Kyrgyzstan: '+996', Laos: '+856',
  Latvia: '+371', Lebanon: '+961', Lesotho: '+266', Liberia: '+231', Libya: '+218', Liechtenstein: '+423', Lithuania: '+370', Luxembourg: '+352', Madagascar: '+261', Malawi: '+265',
  Malaysia: '+60', Maldives: '+960', Mali: '+223', Malta: '+356', 'Marshall Islands': '+692', Mauritania: '+222', Mauritius: '+230', Mexico: '+52', Micronesia: '+691', Moldova: '+373',
  Monaco: '+377', Mongolia: '+976', Montenegro: '+382', Morocco: '+212', Mozambique: '+258', Myanmar: '+95', Namibia: '+264', Nauru: '+674', Nepal: '+977', Netherlands: '+31',
  'New Zealand': '+64', Nicaragua: '+505', Niger: '+227', Nigeria: '+234', 'North Korea': '+850', 'North Macedonia': '+389', Norway: '+47', Oman: '+968', Pakistan: '+92', Palau: '+680',
  Palestine: '+970', Panama: '+507', 'Papua New Guinea': '+675', Paraguay: '+595', Peru: '+51', Philippines: '+63', Poland: '+48', Portugal: '+351', Qatar: '+974', Romania: '+40',
  Russia: '+7', Rwanda: '+250', 'Saint Kitts and Nevis': '+1-869', 'Saint Lucia': '+1-758', 'Saint Vincent and the Grenadines': '+1-784', Samoa: '+685', 'San Marino': '+378', 'Sao Tome and Principe': '+239', 'Saudi Arabia': '+966', Senegal: '+221',
  Serbia: '+381', Seychelles: '+248', 'Sierra Leone': '+232', Singapore: '+65', Slovakia: '+421', Slovenia: '+386', Somalia: '+252', 'South Africa': '+27', 'South Korea': '+82',
  'South Sudan': '+211', Spain: '+34', 'Sri Lanka': '+94', Sudan: '+249', Suriname: '+597', Sweden: '+46', Switzerland: '+41', Syria: '+963', Taiwan: '+886', Tajikistan: '+992',
  Tanzania: '+255', Thailand: '+66', 'Timor-Leste': '+670', Togo: '+228', Tonga: '+676', 'Trinidad and Tobago': '+1-868', Tunisia: '+216', Turkey: '+90', Turkmenistan: '+993', Tuvalu: '+688',
  Uganda: '+256', Ukraine: '+380', 'United Arab Emirates': '+971', 'United Kingdom': '+44', 'United States': '+1', Uruguay: '+598', Uzbekistan: '+998', Vanuatu: '+678', 'Vatican City': '+379', Venezuela: '+58',
  Vietnam: '+84', Yemen: '+967', Zambia: '+260', Zimbabwe: '+263'
};

const phoneInitialDigits = {
  '+1': '2-9', '+7': '7-9', '+20': '1', '+27': '6-8', '+30': '2', '+31': '6-9', '+32': '4-9', '+33': '6-7', '+34': '6-7', '+36': '2-9', '+39': '3-9', '+40': '2-7', '+41': '7-9', '+43': '6-9', '+44': '7-9', '+45': '2-9', '+46': '7-9', '+47': '4-9', '+48': '5-8', '+49': '1-7', '+51': '9', '+52': '1-9', '+53': '5', '+54': '9', '+55': '1-9', '+56': '2-9', '+57': '3-9', '+58': '4', '+60': '1-9', '+61': '4-9', '+62': '8-9', '+63': '9', '+64': '2-9', '+65': '6-9', '+66': '6-9', '+81': '7-9', '+82': '1-9', '+84': '3-9', '+86': '1-9', '+90': '5-9', '+91': '6-9', '+92': '3-9', '+93': '7', '+94': '7-9', '+95': '9', '+98': '9', '+211': '9', '+212': '6-7', '+213': '5-7', '+216': '2-9', '+218': '9', '+220': '3-9', '+221': '7-8', '+222': '2-4', '+223': '6-9', '+224': '6', '+225': '0-9', '+226': '5-7', '+227': '8-9', '+228': '9', '+229': '4-9', '+230': '5-9', '+231': '5-9', '+232': '2-9', '+233': '2-5', '+234': '7-9', '+235': '6-9', '+236': '7-8', '+237': '6-9', '+238': '5-9', '+239': '9', '+240': '2-9', '+241': '0-7', '+242': '0-9', '+243': '8-9', '+244': '9', '+245': '9', '+246': '7', '+248': '2-9', '+249': '9', '+250': '7-8', '+251': '7-9', '+252': '6-9', '+253': '7-8', '+254': '1-7', '+255': '6-8', '+256': '7-9', '+257': '6-9', '+258': '8', '+260': '9', '+261': '2-9', '+262': '6-9', '+263': '7-8', '+264': '8-9', '+265': '8-9', '+266': '5-9', '+267': '7-9', '+268': '7-8', '+269': '3-9', '+290': '2-9', '+291': '1-9', '+297': '5-9', '+298': '2-9', '+299': '2-9', '+350': '5-9', '+351': '9', '+352': '6-9', '+353': '8-9', '+354': '6-9', '+355': '6-9', '+356': '7-9', '+357': '9', '+358': '4-9', '+359': '8-9', '+370': '6-9', '+371': '2-9', '+372': '5-9', '+373': '6-9', '+374': '9', '+375': '2-9', '+376': '3-9', '+377': '6-9', '+378': '3-9', '+379': '3-9', '+380': '5-9', '+381': '6-9', '+382': '6-9', '+385': '9', '+386': '3-9', '+387': '6-9', '+389': '7', '+420': '6-9', '+421': '9', '+423': '6-9', '+500': '1-9', '+501': '6-7', '+502': '3-9', '+503': '6-9', '+504': '3-9', '+505': '5-9', '+506': '6-9', '+507': '6-9', '+508': '5-9', '+509': '3-9', '+590': '6-9', '+591': '6-9', '+592': '6-9', '+593': '9', '+594': '6-9', '+595': '9', '+596': '6-9', '+597': '7-9', '+598': '9', '+599': '5-9', '+670': '7-9', '+672': '4-9', '+673': '7-9', '+674': '7-9', '+675': '7-9', '+676': '7-9', '+677': '7-9', '+678': '5-9', '+679': '7-9', '+680': '4-9', '+681': '4-9', '+682': '7-9', '+683': '7-9', '+685': '7-9', '+686': '7-9', '+687': '7-9', '+688': '7-9', '+689': '7-9', '+690': '7-9', '+691': '3-9', '+692': '2-9', '+850': '1-9', '+852': '5-9', '+853': '6-9', '+855': '1-9', '+856': '2-9', '+880': '1', '+886': '9', '+960': '7-9', '+961': '3-9', '+962': '7-9', '+963': '9', '+964': '7-9', '+965': '5-9', '+966': '5-9', '+967': '7-9', '+968': '7-9', '+970': '5-9', '+971': '5-9', '+972': '5-9', '+973': '3-9', '+974': '3-9', '+975': '1-7', '+976': '8-9', '+977': '9', '+992': '9', '+993': '6-9', '+994': '5-9', '+995': '5-9', '+996': '5-9', '+998': '9'
};

const getPhoneInitialDigits = (country) => {
  const dialCode = countryDialCodes[country];
  return phoneInitialDigits[dialCode] || (dialCode?.startsWith('+1') ? '2-9' : '1-9');
};

const getFullPhoneNumber = (country, localNumber) => {
  const dialCode = countryDialCodes[country].replace(/-/g, '');
  return `${dialCode}${localNumber}`;
};

const getPhoneNumberError = (selectedCountry, localNumber) => {
  if (!selectedCountry) {
    return 'Please select your country.';
  }

  const dialCodeDigits = countryDialCodes[selectedCountry].replace(/\D/g, '');
  if (!/^\d{10}$/.test(localNumber) || dialCodeDigits.length + localNumber.length > 15) {
    return 'Enter a phone number with exactly 10 digits.';
  }

  const allowedInitialDigits = getPhoneInitialDigits(selectedCountry);
  if (!new RegExp(`^[${allowedInitialDigits}]`).test(localNumber)) {
    return `Phone number must start with ${allowedInitialDigits} for ${selectedCountry}.`;
  }

  return '';
};

const translationLanguages = [
  { code: 'en', label: 'English' },
  { code: 'bn', label: 'Bengali' },
  { code: 'hi', label: 'Hindi' },
  { code: 'as', label: 'Assamese' },
  { code: 'gu', label: 'Gujarati' },
  { code: 'kn', label: 'Kannada' },
  { code: 'ml', label: 'Malayalam' },
  { code: 'mr', label: 'Marathi' },
  { code: 'ne', label: 'Nepali' },
  { code: 'pa', label: 'Punjabi' },
  { code: 'ta', label: 'Tamil' },
  { code: 'te', label: 'Telugu' },
  { code: 'ur', label: 'Urdu' },
  { code: 'ar', label: 'Arabic' },
  { code: 'fr', label: 'French' },
  { code: 'de', label: 'German' },
  { code: 'es', label: 'Spanish' },
  { code: 'pt', label: 'Portuguese' },
  { code: 'ru', label: 'Russian' },
  { code: 'zh-CN', label: 'Chinese' },
  { code: 'ja', label: 'Japanese' }
];

function App() {
  // Navigation state
  const [screen, setScreen] = useState('dashboard');
  
  // Form states
  const [name, setName] = useState('');
  const [contactInfo, setContactInfo] = useState('');
  const [country, setCountry] = useState('');
  const [otp, setOtp] = useState('');
  const [detailsError, setDetailsError] = useState('');
  const [otpError, setOtpError] = useState('');
  const [otpRequestLoading, setOtpRequestLoading] = useState(false);
  const [otpVerificationLoading, setOtpVerificationLoading] = useState(false);
  const [authenticatorQrCode, setAuthenticatorQrCode] = useState('');
  const [authenticatorSecret, setAuthenticatorSecret] = useState('');
  const [authenticatorUri, setAuthenticatorUri] = useState('');
  
  // Contact Us states
  const [contactName, setContactName] = useState('');
  const [email, setEmail] = useState('');
  const [message, setMessage] = useState('');
  const [emailError, setEmailError] = useState('');
  const [contactFormError, setContactFormError] = useState('');
  const [contactSaving, setContactSaving] = useState(false);
  const [contactSubmissionId, setContactSubmissionId] = useState(null);

  // Audio Upload & Prediction states (Backend Integration)
  const [selectedFile, setSelectedFile] = useState(null);
  const detectorFileInputRef = useRef(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [translationFile, setTranslationFile] = useState(null);
  const [targetLanguage, setTargetLanguage] = useState('en');
  const [translationLoading, setTranslationLoading] = useState(false);
  const [translationResult, setTranslationResult] = useState(null);
  const [translationError, setTranslationError] = useState('');

  const handlePredictSubmit = async (e) => {
    e.preventDefault();
    if (!selectedFile) {
      setError("Please select a .wav audio file first.");
      return;
    }
    setLoading(true);
    setError(null);

    const formData = new FormData();
    formData.append("file", selectedFile);
    if (name.trim()) formData.append('user_name', name.trim());
    if (country) formData.append('country', country);
    if (country && contactInfo) formData.append('phone_number', getFullPhoneNumber(country, contactInfo));

    try {
      if (!navigator.geolocation) {
        throw new Error('This browser does not support location access.');
      }
      const position = await new Promise((resolve, reject) => {
        navigator.geolocation.getCurrentPosition(resolve, reject, {
          enableHighAccuracy: true,
          maximumAge: 0,
          timeout: 15000,
        });
      });
      formData.append('upload_latitude', String(position.coords.latitude));
      formData.append('upload_longitude', String(position.coords.longitude));
      formData.append('upload_location_accuracy_m', String(position.coords.accuracy));
      formData.append('upload_location_captured_at', new Date(position.timestamp).toISOString());
      formData.append('upload_location_origin_confirmed', 'true');
    } catch (locationError) {
      setError(`GPS location is required: ${locationError.message}`);
      setLoading(false);
      return;
    }

    try {
      const response = await apiFetch("/predict", {
        method: "POST",
        body: formData,
      });

      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || data.error || "Prediction failed");

      setSelectedFile(null);
      if (detectorFileInputRef.current) detectorFileInputRef.current.value = '';
      setResult(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const handleTranslationSubmit = async (e) => {
    e.preventDefault();
    if (!translationFile) {
      setTranslationError('Please select a WAV voice file.');
      return;
    }

    setTranslationLoading(true);
    setTranslationError('');
    setTranslationResult(null);

    const formData = new FormData();
    formData.append('file', translationFile);
    formData.append('target_language', targetLanguage);

    try {
      const response = await apiFetch('/translate', {
        method: 'POST',
        body: formData,
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Translation failed.');
      if (data.translation_pipeline !== 'whisper-english-bridge-v4') {
        throw new Error('The translation backend is outdated. Restart the backend, then try again.');
      }
      setTranslationResult(data);
    } catch (translationRequestError) {
      setTranslationError(translationRequestError.message);
    } finally {
      setTranslationLoading(false);
    }
  };

  const handleGenerateOtp = async (resend = false) => {
    const setRequestError = resend ? setOtpError : setDetailsError;

    if (!name.trim()) {
      setRequestError('Please enter your name.');
      return;
    }

    const phoneNumberError = getPhoneNumberError(country, contactInfo);
    if (phoneNumberError) {
      setRequestError(phoneNumberError);
      return;
    }

    const phoneNumber = getFullPhoneNumber(country, contactInfo);
    setRequestError('');
    if (!resend) {
      setOtp('');
      setOtpError('');
    }
    setOtpRequestLoading(true);

    try {
      const response = await apiFetch('/otp/setup', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          phone_number: phoneNumber,
          local_phone_number: contactInfo,
          name: name.trim(),
          country,
        }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Could not set up the authenticator.');

      setAuthenticatorQrCode(data.qr_code);
      setAuthenticatorSecret(data.secret);
      setAuthenticatorUri(data.provisioning_uri);
      setOtp('');
      setOtpError('');
      setScreen('otp');
    } catch (otpRequestError) {
      setRequestError(
        otpRequestError instanceof TypeError
          ? 'Cannot reach the OTP backend. Start FastAPI on port 8000 and try again.'
          : otpRequestError.message
      );
    } finally {
      setOtpRequestLoading(false);
    }
  };

  const handleOtpContinue = async () => {
    const phoneNumberError = getPhoneNumberError(country, contactInfo);
    if (phoneNumberError) {
      setOtpError(phoneNumberError);
      return;
    }

    if (!/^\d{6}$/.test(otp)) {
      setOtpError('Enter the 6-digit OTP.');
      return;
    }

    const phoneNumber = getFullPhoneNumber(country, contactInfo);
    setOtpVerificationLoading(true);
    setOtpError('');

    try {
      const response = await apiFetch('/otp/verify', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ phone_number: phoneNumber, local_phone_number: contactInfo, code: otp }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Could not verify OTP.');
      setScreen('services');
    } catch (otpVerificationError) {
      setOtpError(otpVerificationError.message);
    } finally {
      setOtpVerificationLoading(false);
    }
  };

  const handleContactContinue = async () => {
    const normalizedName = contactName.trim();
    const normalizedEmail = email.trim();
    const emailPattern = /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/;

    if (!normalizedName) {
      setContactFormError('Please enter your name.');
      return;
    }

    if (!emailPattern.test(normalizedEmail)) {
      setEmailError('Enter a valid email address, such as name@example.com.');
      return;
    }

    if (!message.trim()) {
      setContactFormError('Please enter a message before continuing.');
      return;
    }

    setEmail(normalizedEmail);
    setContactName(normalizedName);
    setEmailError('');
    setContactFormError('');
    setContactSaving(true);

    try {
      const response = await apiFetch('/contact', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: normalizedName, email: normalizedEmail, message: message.trim() }),
      });
      const data = await response.json().catch(() => ({}));
      if (!response.ok) throw new Error(data.detail || 'Could not save your message.');
      setContactSubmissionId(data.id);
      setScreen('contact-success');
    } catch (contactRequestError) {
      setContactFormError(
        contactRequestError instanceof TypeError
          ? 'Cannot reach the backend. Start FastAPI and try again.'
          : contactRequestError.message
      );
    } finally {
      setContactSaving(false);
    }
  };

  const maxLocalPhoneDigits = 10;

  return (
    <div className="relative min-h-screen overflow-hidden bg-white text-gray-900 flex flex-col items-center p-6 font-sans">
      <div className="pointer-events-none absolute inset-0 overflow-hidden" aria-hidden="true">
        <span className="absolute left-[8%] top-[13%] h-12 w-12 rotate-45 border-2 border-rose-950/35 bg-rose-950/20 shadow-lg shadow-rose-950/20" />
        <span className="absolute right-[12%] top-[18%] h-20 w-20 rotate-12 border-2 border-red-950/30 bg-red-900/20 shadow-xl shadow-red-950/20" />
        <span className="absolute left-[18%] bottom-[18%] h-16 w-16 -rotate-12 border-2 border-amber-950/35 bg-amber-900/20 shadow-lg shadow-amber-950/20" />
        <span className="absolute right-[7%] bottom-[12%] h-10 w-10 rotate-45 border-2 border-fuchsia-950/35 bg-fuchsia-950/20 shadow-lg shadow-fuchsia-950/20" />
        <span className="absolute left-[48%] top-[7%] h-6 w-6 rotate-45 bg-red-950/25 shadow-md shadow-red-950/25" />
        <span className="absolute right-[34%] bottom-[8%] h-8 w-8 rounded-full border-2 border-rose-950/30 shadow-md shadow-rose-950/20" />
        <span className="absolute left-[4%] top-[54%] h-14 w-14 border-2 border-amber-950/30 bg-yellow-950/10 shadow-lg shadow-amber-950/20" />
        <span className="absolute right-[43%] top-[28%] h-5 w-5 rotate-45 bg-rose-950/25" />
        <span className="absolute left-[29%] top-[4%] h-9 w-9 rotate-12 border-2 border-red-950/25" />
        <span className="absolute right-[3%] top-[48%] h-14 w-14 rounded-full border-2 border-amber-950/25" />
        <span className="absolute left-[38%] bottom-[5%] h-7 w-16 rotate-12 bg-fuchsia-950/20" />
        <span className="absolute right-[25%] bottom-[25%] h-6 w-6 -rotate-12 border-2 border-rose-950/30 bg-rose-950/10" />
        <span className="absolute left-[2%] bottom-[6%] h-8 w-8 rotate-45 border-2 border-red-950/25" />
        <span className="absolute right-[46%] top-[52%] h-3 w-14 -rotate-45 bg-amber-950/20" />
        <span className="absolute left-[54%] top-[12%] h-4 w-4 rounded-full bg-red-950/25" />
        <span className="absolute right-[18%] top-[6%] h-7 w-7 rotate-45 border-2 border-fuchsia-950/25" />
      </div>
      <div className="relative z-10 flex min-h-full w-full flex-1 flex-col items-center justify-center">
      
      {/* ================= SCREEN 1: DASHBOARD ================= */}
      {screen === 'dashboard' && (
        <div className="max-w-4xl w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8 flex flex-col justify-between min-h-[82vh]">
          {/* Top Header */}
          <div className="relative flex items-center justify-center rounded-xl border border-cyan-300/40 bg-cyan-950/70 p-4 shadow-lg">
            <h1 className="text-center text-2xl font-extrabold text-white">
              Deepfake Voice Detection
            </h1>
            <button 
              onClick={() => setScreen('contact')}
              className="absolute right-4 text-sm bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 px-5 py-2.5 rounded-xl shadow-lg transition font-medium"
            >
              Contact Us
            </button>
          </div>

          {/* Mission & Human Profile Outline Section */}
          <div className="grid grid-cols-1 md:grid-cols-3 gap-6 my-8 items-center">
            <div className="md:col-span-2 bg-gradient-to-br from-cyan-900/70 to-blue-900/70 border border-cyan-300/40 rounded-2xl p-6 shadow-inner">
              <h2 className="text-base font-bold text-white mb-3 uppercase tracking-wider">Our Mission</h2>
              <p className="text-gray-200 leading-relaxed text-sm">
                ​The human voice is our most personal signature—a unique reflection of identity, emotion, and connection. But in an era where artificial intelligence can synthesize human speech with chilling precision, the line between genuine connection and malicious deception has vanished. At the same time, true communication requires breaking down language barriers and turning spoken speech into clear, actionable words.
Exposing deepfakes and fraudulent audio before malicious actors can weaponize them.
Accurately translating and transcribing spoken voice into written words, making communication clear and accessible.
              </p>
            </div>
            
            <div className="flex justify-center items-center">
              <div className="w-full max-w-sm rounded-2xl border border-yellow-300/80 bg-yellow-300 p-3 shadow-lg shadow-cyan-950/30">
                <img
                  src={humanProfile}
                  alt="Hand-drawn side profile of a human with Bengali, Hindi, and English alphabets coming from the mouth"
                  className="w-full h-auto rounded-xl object-contain"
                />
              </div>
            </div>
          </div>

          {/* Start Button */}
          <div className="flex justify-center my-6">
            <button 
              onClick={() => setScreen('start')}
              className="px-10 py-4 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-2xl shadow-2xl transition text-lg tracking-wide transform hover:scale-105"
            >
              Start
            </button>
          </div>

          {/* Developers Section */}
          <div className="rounded-xl border border-cyan-300/40 bg-cyan-950/70 p-5 shadow-lg">
            <h3 className="text-center text-xs font-bold text-white mb-5 uppercase tracking-widest">Our Developers</h3>
            <div className="grid grid-cols-2 md:grid-cols-4 gap-4 text-center">
              {[
                { name: 'Debajyoti Kar', color: 'from-pink-500 to-rose-600' },
                { name: 'Asmita Roy', color: 'from-cyan-500 to-blue-600' },
                { name: 'Subhranil Das', color: 'from-purple-500 to-indigo-600' },
                { name: 'Suraj Saha', color: 'from-amber-500 to-orange-600' }
              ].map((c, idx) => (
                <div key={idx} className="flex flex-col items-center group">
                  <div className={`w-14 h-14 rounded-2xl bg-gradient-to-tr ${c.color} shadow-lg mb-2 flex items-center justify-center font-bold text-white text-lg group-hover:scale-110 transition duration-300`}>
                    {c.name[0]}
                  </div>
                  <span className="text-xs text-gray-200 font-semibold">{c.name}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* ================= SCREEN 2: START (USER DETAILS) ================= */}
      {screen === 'start' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
          <div className="text-center border-b border-white/10 pb-4 mb-6">
            <h2 className="text-xl font-extrabold text-white">Get Started</h2>
          </div>
          
          <div className="space-y-4">
            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Enter your name</label>
              <input 
                type="text" 
                required
                value={name} 
                onChange={(e) => {
                  setName(e.target.value);
                  setDetailsError('');
                }}
                className="w-full bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Country:</label>
              <select
                required
                value={country} 
                onChange={(e) => {
                  setCountry(e.target.value);
                  setContactInfo('');
                  setDetailsError('');
                  setOtpError('');
                }}
                className="w-full bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              >
                <option value="" className="bg-white text-gray-900">Select your country</option>
                {countries.map((countryName) => (
                  <option key={countryName} value={countryName} className="bg-white text-gray-900">{countryName}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Phone number:</label>
              <div className="flex gap-2">
                <span className="flex min-w-20 items-center justify-center rounded-xl border border-gray-300 bg-white px-3 text-sm font-semibold text-gray-900">
                  {country ? countryDialCodes[country] : '+STD'}
                </span>
                <input
                  type="tel"
                  required
                  inputMode="numeric"
                  pattern={country ? `[${getPhoneInitialDigits(country)}][0-9]{9}` : '[0-9]{10}'}
                  minLength={maxLocalPhoneDigits}
                  maxLength={maxLocalPhoneDigits}
                  value={contactInfo}
                  onChange={(e) => {
                    const nextContactInfo = e.target.value.replace(/\D/g, '').slice(0, maxLocalPhoneDigits);
                    const allowedInitialDigits = country ? getPhoneInitialDigits(country) : '';
                    const initialDigitPattern = allowedInitialDigits
                      ? new RegExp(`^[${allowedInitialDigits}]`)
                      : null;

                    if (nextContactInfo && initialDigitPattern && !initialDigitPattern.test(nextContactInfo)) {
                      return;
                    }

                    setContactInfo(nextContactInfo);
                    setDetailsError('');
                  }}
                  placeholder="10-digit local phone number"
                  className="min-w-0 flex-1 bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
                />
              </div>
              <p className="mt-1 text-[11px] text-cyan-100/80">
                Enter exactly 10 digits, without the country code.
              </p>
            </div>

            {detailsError && (
              <p className="text-xs text-red-300" role="alert">{detailsError}</p>
            )}

            <button 
              onClick={() => handleGenerateOtp()}
              disabled={otpRequestLoading}
              className="w-full mt-4 py-3.5 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-xl shadow-lg transition text-sm disabled:cursor-not-allowed disabled:opacity-50"
            >
                {otpRequestLoading ? 'Creating QR code...' : 'Set Up Free Authenticator'}
            </button>
          </div>
        </div>
      )}

      {/* ================= SCREEN 3: ENTER OTP ================= */}
      {screen === 'otp' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8 text-center">
          <h2 className="text-lg font-bold text-white mb-6">Authenticator code</h2>
          <p className="text-xs text-gray-300 mb-2">
            Scan this QR code with an authenticator app. Enter its current 6-digit code. Your setup remains valid after page or backend restarts.
          </p>
          {authenticatorQrCode && (
            <div className="mb-4 flex flex-col items-center gap-3 rounded-xl bg-white p-4">
              <img src={authenticatorQrCode} alt="Authenticator setup QR code" className="h-60 w-60 object-contain" />
              <p className="text-xs font-semibold text-gray-700">Or enter this setup key in the app:</p>
              <code className="select-all break-all text-center text-xs tracking-wider text-gray-900">{authenticatorSecret}</code>
              <button
                type="button"
                onClick={() => navigator.clipboard?.writeText(authenticatorSecret)}
                className="rounded-lg bg-cyan-700 px-3 py-2 text-xs font-bold text-white"
              >
                Copy setup key
              </button>
              <a href={authenticatorUri} className="text-xs font-semibold text-cyan-800 underline">
                Open in Authenticator
              </a>
            </div>
          )}
          <p className="text-xs mb-4 font-semibold text-yellow-200">
            Authenticator codes refresh every 30 seconds.
          </p>
          
          <input 
            type="tel"
            required
            inputMode="numeric"
            pattern="[0-9]{6}"
            maxLength={6}
            value={otp} 
            onChange={(e) => {
              setOtp(e.target.value.replace(/\D/g, '').slice(0, 6));
              setOtpError('');
            }}
            placeholder="• • • • • •"
            className="w-full bg-white border border-white/20 rounded-xl p-3.5 text-center tracking-widest text-lg mb-6 focus:outline-none focus:border-cyan-400 text-gray-900 font-bold"
          />

          {otpError && (
            <p className="mb-4 text-xs text-red-300" role="alert">{otpError}</p>
          )}

          <button 
            onClick={handleOtpContinue}
            disabled={otp.length !== 6 || otpVerificationLoading}
            className="w-full py-3.5 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-xl shadow-lg transition text-sm disabled:cursor-not-allowed disabled:opacity-40"
          >
            {otpVerificationLoading ? 'Verifying...' : 'Continue'}
          </button>
          <button
            type="button"
            onClick={() => handleGenerateOtp(true)}
            disabled={otpRequestLoading}
            className="mt-3 w-full py-2 text-sm font-semibold text-cyan-100 underline disabled:cursor-not-allowed disabled:opacity-50"
          >
            {otpRequestLoading ? 'Creating QR code...' : 'Generate a new QR code'}
          </button>
        </div>
      )}

      {/* ================= SCREEN 4: SELECT THE SERVICE ================= */}
      {screen === 'services' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
          <h2 className="text-lg font-bold text-center mb-6 text-white">Select the Service</h2>
          
          <div className="space-y-4">
            <button 
              onClick={() => setScreen('detector')}
              className="w-full p-4 bg-gradient-to-r from-cyan-900/70 to-blue-900/70 hover:from-cyan-800/80 hover:to-blue-800/80 border border-cyan-300/40 rounded-xl text-left transition flex justify-between items-center shadow-md group"
            >
              <span className="font-semibold text-sm text-white group-hover:text-cyan-300 transition">Check voice authenticity</span>
              <span className="text-cyan-400 font-bold text-lg">→</span>
            </button>

            <button 
              onClick={() => setScreen('translator')}
              className="w-full p-4 bg-gradient-to-r from-cyan-900/70 to-blue-900/70 hover:from-cyan-800/80 hover:to-blue-800/80 border border-cyan-300/40 rounded-xl text-left transition flex justify-between items-center shadow-md group"
            >
              <span className="font-semibold text-sm text-white group-hover:text-yellow-200 transition">Translate voice to text</span>
              <span className="text-yellow-200 font-bold text-lg">→</span>
            </button>

            <button
              onClick={() => setScreen('voice-compare')}
              className="w-full p-4 bg-gradient-to-r from-cyan-900/70 to-blue-900/70 hover:from-cyan-800/80 hover:to-blue-800/80 border border-cyan-300/40 rounded-xl text-left transition flex justify-between items-center shadow-md group"
            >
              <span className="flex items-center gap-2.5 font-semibold text-sm text-white group-hover:text-pink-200 transition">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-4 w-4 text-pink-300">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M12 3a3 3 0 0 0-3 3v6a3 3 0 0 0 6 0V6a3 3 0 0 0-3-3Z" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M19 10v2a7 7 0 0 1-14 0v-2M12 19v3M8 22h8" />
                </svg>
                Voice
              </span>
              <span className="text-pink-300 font-bold text-lg">→</span>
            </button>

            <button
              onClick={() => setScreen('users-history')}
              className="w-full p-4 bg-gradient-to-r from-cyan-900/70 to-blue-900/70 hover:from-cyan-800/80 hover:to-blue-800/80 border border-cyan-300/40 rounded-xl text-left transition flex justify-between items-center shadow-md group"
            >
              <span className="flex items-center gap-2.5 font-semibold text-sm text-white group-hover:text-cyan-200 transition">
                <svg viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="h-4 w-4 text-cyan-300">
                  <path strokeLinecap="round" strokeLinejoin="round" d="M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2" />
                  <circle cx="9" cy="7" r="4" />
                  <path strokeLinecap="round" strokeLinejoin="round" d="M22 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75" />
                </svg>
                Users &amp; History Log
              </span>
              <span className="text-cyan-300 font-bold text-lg">→</span>
            </button>
          </div>
        </div>
      )}

      {/* ================= SCREEN 4C: USERS & HISTORY LOG ================= */}
      {screen === 'users-history' && (
        <UsersHistory apiFetch={apiFetch} apiUrl={apiUrl} onBack={() => setScreen('services')} />
      )}

      {/* ================= SCREEN 4B: VOICE CLONE & COMPARISON ================= */}
      {screen === 'voice-compare' && (
        <VoiceComparison
          apiFetch={apiFetch}
          onBack={() => setScreen('services')}
          userProfile={{
            name: name.trim(),
            country,
            phoneNumber: country && contactInfo ? getFullPhoneNumber(country, contactInfo) : '',
          }}
        />
      )}

      {/* ================= SCREEN 5: VOICE TRANSLATOR ================= */}
      {screen === 'translator' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
          <div className="flex justify-between items-center mb-5">
            <h2 className="text-lg font-bold text-white">Voice Translator</h2>
            <button onClick={() => setScreen('services')} className="text-xs text-white/80 hover:text-white font-medium">← Back</button>
          </div>

          <form onSubmit={handleTranslationSubmit} className="space-y-4">
            <div>
              <label className="block text-xs text-gray-100 font-medium mb-1">Translate into:</label>
              <select
                required
                value={targetLanguage}
                onChange={(e) => {
                  setTargetLanguage(e.target.value);
                  setTranslationResult(null);
                }}
                className="w-full bg-gray-900 text-white border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              >
                {translationLanguages.map((language) => (
                  <option key={`${language.code}-target`} value={language.code} className="bg-gray-900 text-white">{language.label}</option>
                ))}
              </select>
            </div>

            <input
              type="file"
              required
              accept="audio/*,.wav,.mp3,.m4a,.flac,.ogg,.webm"
              onChange={(e) => {
                setTranslationFile(e.target.files[0] || null);
                setTranslationResult(null);
                setTranslationError('');
              }}
                className="block w-full text-xs text-white file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-fuchsia-500 file:text-white hover:file:opacity-90"
            />

            <button
              type="submit"
              disabled={translationLoading || !translationFile}
              className="w-full py-3.5 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-xl shadow-lg transition text-sm disabled:cursor-not-allowed disabled:opacity-40"
            >
              {translationLoading ? 'Loading speech model and translating...' : 'Translate Voice'}
            </button>
          </form>

          {translationError && <p className="mt-4 text-xs text-yellow-200" role="alert">{translationError}</p>}

          {translationResult && (
            <div className="mt-5 space-y-3">
              <section className="rounded-xl border border-white/20 bg-black/30 p-3">
                <h3 className="mb-2 text-xs font-semibold text-cyan-200">
                  Translation ({translationLanguages.find(({ code }) => code === translationResult.target_language)?.label || translationResult.target_language})
                </h3>
                <p className="whitespace-pre-wrap break-words text-sm text-white">{translationResult.translated_text}</p>
              </section>
              
                
            </div>
          )}
        </div>
      )}

      {/* ================= SCREEN 6: BACKEND VOICE AUTHENTICITY DETECTOR ================= */}
      {screen === 'detector' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-lg font-bold text-white">Voice Authenticity Check</h2>
            <button onClick={() => setScreen('services')} className="text-xs text-pink-400 hover:text-pink-300 font-medium">← Back</button>
          </div>

          <form onSubmit={handlePredictSubmit} className="space-y-4">
            <p className="text-xs leading-relaxed text-gray-200">
              upload a WAV audio file for authenticity analysis
            </p>
            <div className="border-2 border-dashed border-indigo-400/40 rounded-xl p-6 text-center hover:border-cyan-400 transition cursor-pointer bg-black/20">
              <input
              ref={detectorFileInputRef}
              type="file" 
              required
                accept=".wav" 
                onChange={(e) => { setSelectedFile(e.target.files[0]); setResult(null); setError(null); }}
                className="block w-full text-xs text-white file:mr-4 file:py-2.5 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-bold file:bg-gradient-to-r file:from-cyan-500 file:to-blue-600 file:text-white hover:file:opacity-90"
              />
            </div>

            {selectedFile && (
              <p className="text-xs text-gray-300 truncate">
                Selected: <span className="text-cyan-300 font-semibold">{selectedFile.name}</span>
              </p>
            )}

            <button
              type="submit"
              disabled={loading}
              className="w-full py-3.5 px-4 bg-gradient-to-r from-pink-500 to-purple-600 hover:from-pink-600 hover:to-purple-700 font-bold rounded-xl shadow-lg transition disabled:opacity-50 text-sm"
            >
              {loading ? "Analyzing Audio..." : "Detect Deepfake"}
            </button>
          </form>

          {error && (
            <div className="mt-4 p-3 bg-red-950/80 border border-red-500/50 rounded-xl text-red-200 text-xs shadow-md">
              {error}
            </div>
          )}

          {result && (
            <div className={`mt-6 p-4 rounded-xl border text-center shadow-lg ${
              result.prediction.includes("Fake") ? "bg-rose-950/60 border-rose-500/60" : "bg-emerald-950/60 border-emerald-500/60"
            }`}>
              <h3 className="text-xs font-bold uppercase tracking-wider text-gray-300 mb-1">Analysis Result</h3>
              <p className={`text-base font-extrabold ${result.prediction.includes("Fake") ? "text-rose-400" : "text-emerald-400"}`}>
                {result.prediction}
              </p>
              <p className="text-xs text-gray-200 mt-1">Confidence: <span className="font-bold">{result.confidence}%</span></p>

              <div className="mt-4 rounded-xl border border-cyan-400/40 bg-slate-950/60 p-3 text-left">
                <h4 className="text-xs font-bold uppercase tracking-wider text-cyan-300">Cybersecurity Status</h4>
                <p className="mt-2 text-xs text-white">
                  Protection: <span className="font-bold">{result.voice_protection?.protection_status || 'Unknown'}</span>
                </p>
                <p className="mt-1 text-xs text-gray-200">
                  Watermark: {result.voice_protection?.watermark_status || 'Not available'}
                </p>
                <p className="mt-2 break-all text-[10px] text-gray-300">
                  SHA-256: {result.audio_sha256 || 'Not available'}
                </p>
              </div>

              <div className="mt-4 rounded-xl border border-cyan-400/40 bg-slate-950/60 p-3 text-left">
                <h4 className="text-xs font-bold uppercase tracking-wider text-cyan-300">Upload location (approximate)</h4>
                {result.upload_location ? (
                  <>
                    {result.upload_location.building_name && (
                      <p className="mt-2 text-xs text-white">
                        Nearby building (estimated): {result.upload_location.building_name}
                      </p>
                    )}
                    {result.upload_location.floor_number && (
                      <p className="mt-1 text-xs text-white">
                        Nearby floor (estimated): {result.upload_location.floor_number}
                      </p>
                    )}
                    <p className="mt-2 text-xs text-white">
                      Nearby place (estimated): {result.upload_location.place_name || 'Unavailable'}
                    </p>
                    <p className="mt-1 text-xs text-white">
                      State: {result.upload_location.state || 'Unavailable'}
                    </p>
                    <p className="mt-1 text-[10px] text-gray-300">
                      Accuracy: {Math.round(result.upload_location.accuracy_m)} m
                    </p>
                    <p className="mt-1 text-[10px] text-gray-300">
                      GPS fix captured: {new Date(result.upload_location.captured_at).toLocaleString(undefined, {
                        year: 'numeric',
                        month: 'numeric',
                        day: 'numeric',
                        hour: 'numeric',
                        minute: '2-digit',
                        second: '2-digit',
                        timeZoneName: 'short',
                      })}
                    </p>
                  </>
                ) : (
                  <p className="mt-2 text-xs text-gray-300">Not provided</p>
                )}
                
              </div>

              <div className="mt-4 rounded-xl border border-amber-300/40 bg-amber-950/30 p-3 text-left">
                <h4 className="text-xs font-bold uppercase tracking-wider text-amber-200">Why this result</h4>
                <p className="mt-2 text-xs leading-relaxed text-gray-100">{result.explanation || 'The detector compared the audio with patterns learned from real and synthetic voice samples.'}</p>
                <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                  <p className="rounded-lg bg-black/30 p-2 text-gray-200">Fake match: <span className="font-bold text-rose-300">{typeof result.fake_probability === 'number' ? `${result.fake_probability.toFixed(1)}%` : 'Not available'}</span></p>
                  <p className="rounded-lg bg-black/30 p-2 text-gray-200">Real match: <span className="font-bold text-emerald-300">{typeof result.real_probability === 'number' ? `${result.real_probability.toFixed(1)}%` : 'Not available'}</span></p>
                </div>
                <p className="mt-2 text-[10px] text-gray-300">
                  
                </p>
              </div>

              <div className="mt-4 rounded-xl border border-cyan-400/40 bg-slate-950/60 p-3 text-left">
                <h4 className="text-xs font-bold uppercase tracking-wider text-cyan-300">Voice-Removed Copy</h4>
                <p className="mt-2 text-xs text-white">
                  {result.voice_protection?.voice_removed_copy_created
                    ? 'A same-duration silent WAV copy was created.'
                    : 'Not applied because this result was not classified as a real voice.'}
                </p>
                {result.protected_audio_url && (
                  <a
                    href={apiUrl(result.protected_audio_url)}
                    className="mt-3 inline-flex rounded-lg bg-cyan-600 px-3 py-2 text-xs font-bold text-white transition hover:bg-cyan-500"
                    download
                  >
                    Download silent WAV copy...
                  </a>
                )}
                <p className="mt-3 text-[10px] leading-relaxed text-gray-300">
                  The silent copy contains no voice sample and is unusable for cloning. 
                </p>
              </div>
            </div>
          )}
        </div>
      )}

      {/* ================= SCREEN 6: CONTACT US ================= */}
      {screen === 'contact' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8">
          <div className="flex justify-between items-center mb-6 border-b border-white/10 pb-3">
            <h2 className="text-lg font-bold text-white">Contact Us</h2>
            <button onClick={() => setScreen('dashboard')} className="text-xs text-gray-300 hover:text-white font-medium">← Home</button>
          </div>

          <div className="space-y-4">
            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Name:</label>
              <input
                type="text"
                required
                maxLength={120}
                autoComplete="name"
                value={contactName}
                onChange={(e) => {
                  setContactName(e.target.value);
                  setContactFormError('');
                }}
                placeholder="Your name"
                className="w-full bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              />
            </div>

            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Email:</label>
              <input 
                type="email" 
                required
                maxLength={254}
                autoComplete="email"
                value={email} 
                onChange={(e) => {
                  setEmail(e.target.value);
                  setEmailError('');
                }}
                className="w-full bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              />
            </div>

            {emailError && (
              <p className="text-xs text-yellow-200" role="alert">{emailError}</p>
            )}

            <div>
              <label className="block text-xs text-gray-300 font-medium mb-1">Message:</label>
              <textarea
                required
                maxLength={2000}
                rows={5}
                value={message}
                onChange={(e) => {
                  setMessage(e.target.value);
                  setContactFormError('');
                }}
                placeholder="How can we help?"
                className="w-full resize-y bg-white text-gray-900 border border-white/20 rounded-xl p-3 text-sm focus:outline-none focus:border-cyan-400 transition"
              />
            </div>

            {contactFormError && (
              <p className="text-xs text-yellow-200" role="alert">{contactFormError}</p>
            )}

            <button 
              onClick={handleContactContinue}
              disabled={contactSaving}
              className="w-full mt-2 py-3.5 bg-gradient-to-r from-pink-500 to-purple-600 hover:opacity-90 font-bold rounded-xl shadow-lg transition text-sm disabled:cursor-not-allowed disabled:opacity-50"
            >
              {contactSaving ? 'Saving message...' : 'Save Message'}
            </button>
          </div>
        </div>
      )}

      {/* ================= SCREEN 7: CONTACT SUCCESS ================= */}
      {screen === 'contact-success' && (
        <div className="max-w-md w-full bg-cyan-700/90 backdrop-blur-xl border border-cyan-300/60 rounded-2xl shadow-2xl p-8 text-center space-y-6">
          <div className="p-5 bg-cyan-950/60 border border-cyan-300/40 rounded-xl shadow-lg">
            <p className="text-cyan-100 font-bold text-sm">Your message was saved</p>
            <p className="mt-2 text-xs text-cyan-100/80">Reference: {contactSubmissionId}</p>
            <p className="mt-2 text-xs text-cyan-100/80">It is stored in the configured database; email delivery is not configured.</p>
          </div>
          <div className="rounded-xl border border-cyan-300/40 bg-black/20 p-4 text-left">
            <p className="text-xs font-semibold text-cyan-100">From: {contactName}</p>
            <p className="text-xs font-semibold text-cyan-100">To: {email}</p>
            <p className="mt-3 whitespace-pre-wrap break-words text-sm text-white">{message}</p>
          </div>
          <button 
            onClick={() => setScreen('dashboard')}
            className="py-3 px-6 bg-white/20 hover:bg-white/30 text-xs font-bold rounded-xl transition shadow-md"
          >
            Return to Dashboard
          </button>
   </div>
      )}
      </div>
    </div>
  );
}

export default App;