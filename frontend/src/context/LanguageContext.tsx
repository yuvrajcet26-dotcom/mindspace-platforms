import React, { createContext, useContext, useState } from "react";

export type Language = "en" | "hi";

const DICTIONARY: Record<Language, Record<string, string>> = {
  en: {
    brandTagline: "Where Technology Meets Emotional Support",
    navHome: "Home",
    navAbout: "About",
    navFeatures: "Features",
    navHowItWorks: "How It Works",
    navResources: "Resources",
    navContact: "Contact",
    signIn: "Sign In",
    getStarted: "Get Started",
    heroTitle: "Your Mind Matters. Your Wellbeing Comes First.",
    heroSubtitle:
      "A supportive digital space designed to help students understand their emotions, build healthy habits and connect with the right support.",
    exploreMindspace: "Explore MindSpace",
    yourWellbeing: "Your Wellbeing",
    dailyCheckin: "Daily Check-in",
    letsTalk: "Let's Talk",
    yourProgress: "Your Progress",
    studyBalance: "Study-Life Balance",
    emotionalWellness: "Emotional Wellness",
    supportCentre: "Support Centre",
    talkToCounselor: "Talk to a Counselor",
  },
  hi: {
    brandTagline: "जहाँ तकनीक और भावनात्मक सहयोग मिलते हैं",
    navHome: "होम",
    navAbout: "हमारे बारे में",
    navFeatures: "विशेषताएँ",
    navHowItWorks: "यह कैसे काम करता है",
    navResources: "संसाधन हब",
    navContact: "संपर्क",
    signIn: "साइन इन",
    getStarted: "शुरू करें",
    heroTitle: "आपका मन महत्वपूर्ण है। आपकी भलाई सबसे पहले आती है।",
    heroSubtitle:
      "छात्रों को अपनी भावनाओं को समझने, स्वस्थ आदतें बनाने और सही सहायता से जुड़ने में मदद करने के लिए एक सहयोगी डिजिटल स्पेस।",
    exploreMindspace: "MindSpace एक्सप्लोर करें",
    yourWellbeing: "आपकी भलाई",
    dailyCheckin: "दैनिक चेक-इन",
    letsTalk: "आइए बात करें",
    yourProgress: "आपकी प्रगति",
    studyBalance: "अध्ययन-जीवन संतुलन",
    emotionalWellness: "भावनात्मक स्वास्थ्य",
    supportCentre: "सहायता केंद्र",
    talkToCounselor: "काउंसलर से बात करें",
  },
};

interface LanguageContextValue {
  language: Language;
  setLanguage: (lang: Language) => void;
  t: (key: string) => string;
}

const LanguageContext = createContext<LanguageContextValue>({
  language: "en",
  setLanguage: () => {},
  t: (k) => k,
});

export function LanguageProvider({ children }: { children: React.ReactNode }) {
  const [language, setLangState] = useState<Language>(
    () => (localStorage.getItem("mindspace_lang") as Language) || "en"
  );

  const setLanguage = (lang: Language) => {
    setLangState(lang);
    localStorage.setItem("mindspace_lang", lang);
  };

  const t = (key: string) => DICTIONARY[language][key] || DICTIONARY.en[key] || key;

  return (
    <LanguageContext.Provider value={{ language, setLanguage, t }}>
      {children}
    </LanguageContext.Provider>
  );
}

export function useLanguage() {
  return useContext(LanguageContext);
}
