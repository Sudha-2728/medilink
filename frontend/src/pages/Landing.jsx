import {
  Activity, ClipboardCheck, FileText, Heart, Hospital, Lock, Network,
  ShieldCheck, Sparkles, Stethoscope, User,
} from 'lucide-react';
import { Link } from 'react-router-dom';

export default function Landing() {
  return (
    <div className="min-h-screen bg-white text-gray-900">
      <NavBar />
      <Hero />
      <TrustBar />
      <Portals />
      <Features />
      <HowItWorks />
      <AISafety />
      <CTA />
      <Footer />
    </div>
  );
}

function NavBar() {
  return (
    <header className="border-b sticky top-0 bg-white/90 backdrop-blur z-40">
      <div className="max-w-6xl mx-auto px-6 py-4 flex items-center justify-between">
        <div className="flex items-center gap-2.5">
          <div className="bg-gradient-to-br from-blue-600 to-cyan-500 text-white p-2 rounded-lg">
            <Heart className="w-5 h-5" />
          </div>
          <span className="text-lg font-bold">MediLink AI</span>
        </div>
        <nav className="hidden md:flex items-center gap-8 text-sm font-medium text-gray-600">
          <a href="#features" className="hover:text-gray-900">Features</a>
          <a href="#how-it-works" className="hover:text-gray-900">How it works</a>
          <a href="#portals" className="hover:text-gray-900">Portals</a>
        </nav>
        <a
          href="#portals"
          className="bg-blue-600 text-white text-sm font-medium px-4 py-2 rounded-lg hover:bg-blue-700 transition"
        >
          Get Started
        </a>
      </div>
    </header>
  );
}

function Hero() {
  return (
    <section className="relative overflow-hidden bg-gradient-to-b from-blue-50 via-white to-white">
      <div className="max-w-6xl mx-auto px-6 pt-16 pb-20 grid grid-cols-1 lg:grid-cols-2 gap-12 items-center">
        <div>
          <div className="inline-flex items-center gap-2 bg-blue-100 text-blue-700 text-xs font-semibold px-3 py-1.5 rounded-full mb-5">
            <Sparkles className="w-3.5 h-3.5" /> Connected Records. Clearer Decisions. Healthier Tomorrows.
          </div>
          <h1 className="text-4xl md:text-5xl font-bold text-gray-900 leading-tight">
            One health record. <span className="text-blue-600">Every hospital.</span>
          </h1>
          <p className="mt-5 text-lg text-gray-600 max-w-xl">
            MediLink AI gives every patient a single portable ID that follows them across
            hospitals — so any doctor can see the full history, not just what happened in
            their own clinic.
          </p>
          <div className="mt-8 flex flex-wrap gap-3">
            <Link to="/patient/register" className="bg-blue-600 text-white font-medium px-6 py-3 rounded-lg hover:bg-blue-700 transition">
              Register as a Patient
            </Link>
            <a href="#portals" className="bg-white border border-gray-300 text-gray-700 font-medium px-6 py-3 rounded-lg hover:bg-gray-50 transition">
              Explore Portals
            </a>
          </div>
        </div>
        <HeroIllustration />
      </div>
    </section>
  );
}

function HeroIllustration() {
  return (
    <svg viewBox="0 0 480 380" className="w-full h-auto max-w-md mx-auto" role="img" aria-label="Connected hospitals and patient record illustration">
      <circle cx="240" cy="190" r="160" fill="#eff6ff" />
      <circle cx="240" cy="190" r="110" fill="#dbeafe" opacity="0.6" />

      {/* connecting lines */}
      <line x1="240" y1="190" x2="110" y2="90" stroke="#93c5fd" strokeWidth="3" strokeDasharray="6 5" />
      <line x1="240" y1="190" x2="370" y2="100" stroke="#93c5fd" strokeWidth="3" strokeDasharray="6 5" />
      <line x1="240" y1="190" x2="100" y2="290" stroke="#93c5fd" strokeWidth="3" strokeDasharray="6 5" />
      <line x1="240" y1="190" x2="380" y2="290" stroke="#93c5fd" strokeWidth="3" strokeDasharray="6 5" />

      {/* Hospital: building with a medical cross */}
      <g transform="translate(90,65)">
        <rect width="60" height="50" rx="10" fill="#22c55e" />
        <rect x="26" y="14" width="8" height="22" rx="2" fill="white" />
        <rect x="15" y="21" width="30" height="8" rx="2" fill="white" />
      </g>
      <text x="120" y="130" textAnchor="middle" fontSize="10" fontWeight="600" fill="#15803d">Hospital</text>

      {/* AI report reading: document with a spark */}
      <g transform="translate(350,75)">
        <rect width="60" height="50" rx="10" fill="#f59e0b" />
        <rect x="18" y="12" width="24" height="30" rx="3" fill="white" />
        <rect x="22" y="18" width="16" height="2.5" rx="1.25" fill="#f59e0b" />
        <rect x="22" y="24" width="16" height="2.5" rx="1.25" fill="#f59e0b" />
        <rect x="22" y="30" width="10" height="2.5" rx="1.25" fill="#f59e0b" />
        <path d="M42 10l2.5 5.5L50 18l-5.5 2.5L42 26l-2.5-5.5L34 18l5.5-2.5z" fill="white" opacity="0.95" />
      </g>
      <text x="380" y="140" textAnchor="middle" fontSize="10" fontWeight="600" fill="#b45309">AI Report Reading</text>

      {/* Longitudinal timeline */}
      <g transform="translate(80,265)">
        <rect width="60" height="50" rx="10" fill="#8b5cf6" />
        <circle cx="17" cy="25" r="4" fill="white" />
        <circle cx="30" cy="25" r="4" fill="white" />
        <circle cx="43" cy="25" r="4" fill="white" />
        <line x1="17" y1="25" x2="43" y2="25" stroke="white" strokeWidth="2" />
      </g>
      <text x="110" y="335" textAnchor="middle" fontSize="10" fontWeight="600" fill="#6d28d9">Timeline</text>

      {/* Knowledge graph */}
      <g transform="translate(360,265)">
        <rect width="60" height="50" rx="10" fill="#ec4899" />
        <circle cx="30" cy="16" r="5" fill="white" />
        <circle cx="16" cy="36" r="5" fill="white" />
        <circle cx="44" cy="36" r="5" fill="white" />
        <line x1="30" y1="16" x2="16" y2="36" stroke="white" strokeWidth="2" />
        <line x1="30" y1="16" x2="44" y2="36" stroke="white" strokeWidth="2" />
        <line x1="16" y1="36" x2="44" y2="36" stroke="white" strokeWidth="2" />
      </g>
      <text x="390" y="335" textAnchor="middle" fontSize="10" fontWeight="600" fill="#be185d">Health Graph</text>

      {/* center: portable EHR ID card */}
      <g transform="translate(170,135)">
        <rect width="140" height="110" rx="16" fill="white" stroke="#2563eb" strokeWidth="3" />
        <text x="70" y="22" textAnchor="middle" fontSize="10" fontWeight="700" fill="#2563eb" letterSpacing="0.5">MEDILINK EHR</text>
        <circle cx="35" cy="52" r="16" fill="#2563eb" />
        <circle cx="35" cy="46" r="6" fill="white" />
        <path d="M23 62c2-7 8-9 12-9s10 2 12 9" stroke="white" strokeWidth="2.5" fill="none" strokeLinecap="round" />
        <rect x="60" y="42" width="66" height="7" rx="3.5" fill="#dbeafe" />
        <rect x="60" y="55" width="50" height="7" rx="3.5" fill="#dbeafe" />
        <rect x="16" y="82" width="108" height="14" rx="4" fill="#eff6ff" stroke="#bfdbfe" />
        <text x="70" y="92" textAnchor="middle" fontSize="9" fontFamily="monospace" fill="#1e40af">ML-EHR-2026-1042</text>
      </g>
    </svg>
  );
}

function TrustBar() {
  const items = [
    { icon: Network, label: 'Multi-hospital network' },
    { icon: Sparkles, label: 'AI-assisted, human-reviewed' },
    { icon: ShieldCheck, label: 'Evidence-grounded insights' },
    { icon: ClipboardCheck, label: 'Full consent & audit trail' },
  ];
  return (
    <section className="border-y bg-gray-50">
      <div className="max-w-6xl mx-auto px-6 py-6 flex flex-wrap justify-center gap-x-10 gap-y-3">
        {items.map(({ icon: Icon, label }) => (
          <div key={label} className="flex items-center gap-2 text-sm font-medium text-gray-600">
            <Icon className="w-4 h-4 text-blue-600" /> {label}
          </div>
        ))}
      </div>
    </section>
  );
}

function Portals() {
  return (
    <section id="portals" className="max-w-5xl mx-auto px-6 py-20">
      <div className="text-center mb-10">
        <h2 className="text-2xl md:text-3xl font-bold text-gray-900">Choose your portal</h2>
        <p className="text-gray-600 mt-2">Every account type sees exactly what it needs — nothing more.</p>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <PortalCard
          to="/patient/login"
          icon={<User className="w-6 h-6" />}
          color="blue"
          title="Patient"
          description="View your medical history, upload reports, and manage your EHR ID."
        />
        <PortalCard
          to="/hospital/login"
          icon={<Hospital className="w-6 h-6" />}
          color="green"
          title="Hospital"
          description="Look up any patient by EHR ID and record new visits to their timeline."
        />
        <PortalCard
          to="/admin/login"
          icon={<Lock className="w-6 h-6" />}
          color="purple"
          title="Admin"
          description="Provision hospitals onto the network and monitor system-wide activity."
        />
      </div>
    </section>
  );
}

function PortalCard({ to, icon, color, title, description }) {
  const colorClasses = {
    blue: 'bg-blue-50 border-blue-200 hover:border-blue-400 hover:shadow-lg hover:shadow-blue-100',
    green: 'bg-green-50 border-green-200 hover:border-green-400 hover:shadow-lg hover:shadow-green-100',
    purple: 'bg-purple-50 border-purple-200 hover:border-purple-400 hover:shadow-lg hover:shadow-purple-100',
  };
  const iconBg = {
    blue: 'bg-gradient-to-br from-blue-500 to-blue-700',
    green: 'bg-gradient-to-br from-green-500 to-green-700',
    purple: 'bg-gradient-to-br from-purple-500 to-purple-700',
  };
  const linkColor = { blue: 'text-blue-700', green: 'text-green-700', purple: 'text-purple-700' };

  return (
    <Link to={to} className={`block border rounded-xl p-6 text-left transition ${colorClasses[color]}`}>
      <div className={`${iconBg[color]} text-white w-11 h-11 rounded-lg flex items-center justify-center mb-4 shadow-sm`}>
        {icon}
      </div>
      <h3 className="text-lg font-bold text-gray-900 mb-1">{title} Portal</h3>
      <p className="text-sm text-gray-600">{description}</p>
      <span className={`inline-block mt-4 text-sm font-semibold ${linkColor[color]}`}>Sign in →</span>
    </Link>
  );
}

function Features() {
  const features = [
    { icon: Activity, color: 'text-blue-600 bg-blue-50', title: 'Longitudinal Timeline', description: 'Every visit and report, from every hospital, in one chronological view — ordered by medical date, not upload date.' },
    { icon: Sparkles, color: 'text-purple-600 bg-purple-50', title: 'AI Report Reading', description: 'Upload a lab report or prescription and get a structured, confidence-scored summary — never written to your record automatically.' },
    { icon: Stethoscope, color: 'text-green-600 bg-green-50', title: 'Patient Intelligence Brief', description: 'Automatic detection of medication changes, potential allergy conflicts, and information gaps — always evidence-linked.' },
    { icon: Network, color: 'text-indigo-600 bg-indigo-50', title: 'Health Knowledge Graph', description: 'An interactive map of conditions, medications, and hospitals — click any node to see exactly where that fact came from.' },
    { icon: ShieldCheck, color: 'text-orange-600 bg-orange-50', title: 'Consent & Access Control', description: 'Patients decide what each hospital can see, with a full, patient-visible log of every access.' },
    { icon: FileText, color: 'text-cyan-600 bg-cyan-50', title: 'Evidence-Grounded AI Assistant', description: 'Ask a question about a patient\'s history and get an answer backed by citations — or an honest "not enough evidence."' },
  ];
  return (
    <section id="features" className="bg-gray-50 border-y">
      <div className="max-w-6xl mx-auto px-6 py-20">
        <div className="text-center mb-12">
          <h2 className="text-2xl md:text-3xl font-bold text-gray-900">Built for real clinical workflows</h2>
          <p className="text-gray-600 mt-2 max-w-xl mx-auto">Every feature keeps a clinician in the loop and shows its evidence.</p>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {features.map(({ icon: Icon, color, title, description }) => (
            <div key={title} className="bg-white border border-gray-200 rounded-xl p-6 hover:shadow-md transition">
              <div className={`${color} w-11 h-11 rounded-lg flex items-center justify-center mb-4`}>
                <Icon className="w-5 h-5" />
              </div>
              <h3 className="font-bold text-gray-900 mb-1.5">{title}</h3>
              <p className="text-sm text-gray-600 leading-relaxed">{description}</p>
            </div>
          ))}
        </div>
      </div>
    </section>
  );
}

function HowItWorks() {
  return (
    <section id="how-it-works" className="max-w-5xl mx-auto px-6 py-20">
      <div className="text-center mb-12">
        <h2 className="text-2xl md:text-3xl font-bold text-gray-900">How it works</h2>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
        <Step
          number="1"
          color="bg-blue-600"
          title="Patient registers"
          description="A unique EHR ID is generated automatically — no paperwork, no waiting."
        />
        <Step
          number="2"
          color="bg-green-600"
          title="Any hospital can pull their history"
          description="Staff enter the EHR ID and see every past visit, diagnosis, and medication — from any hospital on the network."
        />
        <Step
          number="3"
          color="bg-purple-600"
          title="AI helps read uploaded reports"
          description="Patients can ask AI to summarize a report; hospital staff can use that summary to save time recording a visit."
        />
      </div>
    </section>
  );
}

function Step({ number, color, title, description }) {
  return (
    <div className="text-center md:text-left">
      <div className={`w-10 h-10 rounded-full ${color} text-white font-bold flex items-center justify-center mb-4 mx-auto md:mx-0`}>
        {number}
      </div>
      <h4 className="font-bold text-gray-900 mb-1.5">{title}</h4>
      <p className="text-sm text-gray-600 leading-relaxed">{description}</p>
    </div>
  );
}

function AISafety() {
  return (
    <section className="bg-purple-50 border-y">
      <div className="max-w-4xl mx-auto px-6 py-16 text-center">
        <div className="inline-flex items-center gap-2 bg-white border border-purple-200 text-purple-700 text-sm font-medium px-4 py-2 rounded-full mb-4">
          <Sparkles className="w-4 h-4" /> AI-assisted, human-reviewed
        </div>
        <p className="text-gray-700 max-w-xl mx-auto leading-relaxed">
          AI never writes to a medical record by itself. It only suggests a diagnosis or
          medication list from an uploaded report — a hospital staff member always reviews
          it before anything is saved.
        </p>
      </div>
    </section>
  );
}

function CTA() {
  return (
    <section className="max-w-5xl mx-auto px-6 py-20">
      <div className="bg-gradient-to-br from-blue-600 to-cyan-600 rounded-2xl px-8 py-14 text-center text-white">
        <h2 className="text-2xl md:text-3xl font-bold mb-3">Ready to see MediLink AI in action?</h2>
        <p className="text-blue-100 max-w-lg mx-auto mb-8">
          Register as a patient in under a minute, or sign in to a hospital or admin portal to explore the network.
        </p>
        <div className="flex flex-wrap justify-center gap-3">
          <Link to="/patient/register" className="bg-white text-blue-700 font-semibold px-6 py-3 rounded-lg hover:bg-blue-50 transition">
            Register as a Patient
          </Link>
          <a href="#portals" className="border border-white/60 text-white font-semibold px-6 py-3 rounded-lg hover:bg-white/10 transition">
            View All Portals
          </a>
        </div>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="border-t py-10">
      <div className="max-w-6xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
        <div className="flex items-center gap-2.5">
          <div className="bg-gradient-to-br from-blue-600 to-cyan-500 text-white p-1.5 rounded-lg">
            <Heart className="w-4 h-4" />
          </div>
          <span className="font-bold text-gray-900">MediLink AI</span>
        </div>
        <p className="text-sm text-gray-500 text-center">Connected Records. Clearer Decisions. Healthier Tomorrows.</p>
      </div>
    </footer>
  );
}
