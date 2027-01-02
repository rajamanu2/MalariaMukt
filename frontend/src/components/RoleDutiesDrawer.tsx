import { BookOpenCheck, CalendarClock, CheckCircle2, ShieldCheck, X } from "lucide-react";
import { AuthSession } from "../api";

interface Props {
  open: boolean;
  session: AuthSession;
  onClose: () => void;
}

interface RoleDutySpec {
  level: string;
  title: string;
  mandate: string;
  daily: string[];
  weekly: string[];
  monthly: string[];
}

const ROLE_DUTIES: Record<string, RoleDutySpec> = {
  asha: {
    level: "Level 1",
    title: "ASHA (Village / Habitation Frontline Worker)",
    mandate:
      "First-contact fever detection, 24-hour bivalent RDT, supervised radical cure DOT, and household LLIN verification in tribal habitations.",
    daily: [
      "Test every fever case within 24 hours using Bivalent RDT and log M1 entry immediately.",
      "Deliver Day-1 notification (1–3–7 SLA) to ANM/MPHW and initiate supervised ACT/CQ.",
      "Perform 72-hour fever clearance check & 14-day Primaquine DOT follow-up (check G6PD/pregnancy).",
      "Escalate severe malaria danger signs immediately via 108 referral.",
    ],
    weekly: [
      "Lead Friday Dry Day house-to-house container emptying & larvicidal source reduction.",
      "Reconcile RDT/ACT/PQ stock with ANM and report missed habitations.",
    ],
    monthly: [
      "Complete fortnightly house-to-house Active Case Detection (ACD) across 100% of households (26 Sep 2025 NCVBDC advisory).",
      "Verify actual nocturnal LLIN sleeping usage and attend PHC refresher training.",
    ],
  },
  anm: {
    level: "Level 2",
    title: "ANM (Sub-Centre Maternal & Fever Surveillance)",
    mandate:
      "Sub-centre clinical triage, pregnancy/infant malaria safety guardrails, M1/M2 slide submission, and Day-7 RACD coordination.",
    daily: [
      "Validate ASHA RDT positives, prepare thick/thin blood smears (M2), and enforce pregnancy/G6PD treatment guardrails.",
      "Track Day-1 notification SLA and ensure zero treatment delay for pregnant women and children.",
    ],
    weekly: [
      "Compile Sub-Centre IHIP Form S/P/L line-list and audit ASHA RDT/ACT buffer stock.",
      "Conduct Friday Dry Day community awareness & antenatal LLIN distribution.",
    ],
    monthly: [
      "Lead Day-7 Reactive Case Detection (RACD) in 50-household/1km foci around positive cases.",
      "Submit VC1–VC4 reports and participate in PHC microplan review.",
    ],
  },
  mphw: {
    level: "Level 2",
    title: "MPHW / MPHA(M) (Vector Control & Active Surveillance)",
    mandate:
      "Fortnightly house-to-house active fever surveillance, anti-larval Temephos/Gambusia interventions, and IRS/LLIN operational execution.",
    daily: [
      "Conduct active fever surveillance in assigned habitations, collect RDT/blood slides, and log household register.",
      "Inspect perennial streams, check dams, and stagnant pools for An. fluviatilis / An. culicifacies larvae.",
    ],
    weekly: [
      "Execute Friday Dry Day drives and apply Temephos larvicide / Gambusia fish at active breeding sites.",
      "Submit VC1–VC4 vector control progress and report stock/spray pump gaps.",
    ],
    monthly: [
      "Achieve 100% fortnightly habitation coverage with zero missed hamlets.",
      "Support IRS Round 1 & Round 2 wall-spray quality and LLIN nocturnal usage audits.",
    ],
  },
  health_supervisor: {
    level: "Level 3",
    title: "Health Supervisor (Sector / PHC Supervisory Cadre)",
    mandate:
      "Supportive field supervision using the 9-Point Inspection Checklist, M1–M4 register audit, and closing operational gaps.",
    daily: [
      "Verify Day-1 & Day-3 case investigation completeness across assigned Sub-Centres.",
      "Review high-fever villages and cross-check RDT/microscopy concordance.",
    ],
    weekly: [
      "Conduct at least 2 structured 9-Point Supervisory Field Inspections of ASHAs/ANMs/MPHWs.",
      "Audit Friday Dry Day execution and follow up on open corrective actions.",
    ],
    monthly: [
      "Reconcile Sub-Centre M1–M4 & VC1–VC6 registers prior to PHC monthly submission.",
      "Mentor low-performing sub-units under the non-punitive supportive supervision model.",
    ],
  },
  mts: {
    level: "Level 4",
    title: "Malaria Technical Supervisor (MTS)",
    mandate:
      "Technical epidemiology, Day-3 case investigation, Day-7 entomological focus response, and lab microscopy quality assurance.",
    daily: [
      "Complete Day-3 epidemiological investigation (travel history, indigenous vs imported classification) for every positive case.",
      "Monitor 1 km GIS cluster alerts and trigger Rapid Response Team (RRT) containment.",
    ],
    weekly: [
      "Conduct larval density surveys, susceptibility checks, and Day-7 RACD focus verification.",
      "Audit microscopy slide quality (M2) and verify 14-day PQ radical cure adherence.",
    ],
    monthly: [
      "Update PHC high-risk forest-fringe village stratification and 5-year seasonal trend inputs.",
      "Submit technical entomology & cross-notification verification reports to DMO.",
    ],
  },
  mpheo: {
    level: "Level 5",
    title: "MPHEO / Subunit Officer (Block Vector & Logistics)",
    mandate:
      "Block-level M1–M4 & VC1–VC6 consolidation, IRS spray logistics, Friday Dry Day convergence, and migrant border surveillance.",
    daily: [
      "Track block-level fever testing, positive clusters, and urgent severe/cluster escalations.",
      "Monitor RDT, ACT, PQ, Temephos, and IRS insecticide stock across all block PHCs.",
    ],
    weekly: [
      "Consolidate Block VC1–VC6 formats and Friday Dry Day compliance across Gram Panchayats.",
      "Coordinate inter-district migrant cross-notifications and private clinic reporting.",
    ],
    monthly: [
      "Prepare block-level PHC microplan updates and raise DM&HO/ITDA PO logistics/manpower indents.",
      "Present block performance in the 12-Point Monthly District Review.",
    ],
  },
  phc_mo: {
    level: "Level 6",
    title: "Medical Officer (PHC Clinical & Program Lead)",
    mandate:
      "Clinical governance, ICMR CDSS compliance, severe malaria stabilization/referral, Day-3 sign-off, and PHC microplan ownership.",
    daily: [
      "Review all confirmed cases, enforce ICMR-NIMR CDSS dosing & G6PD/pregnancy guardrails, and manage severe referrals.",
      "Sign off Day-3 case investigations and verify 72-hour treatment failure follow-up.",
    ],
    weekly: [
      "Lead PHC weekly review of ASHA/ANM/MPHW fever testing, 1–3–7 SLA compliance, and lab M2 turnaround.",
      "Audit private facility reports and urgent escalations in PHC catchment.",
    ],
    monthly: [
      "Approve PHC Microplan targets (fever, RDT, IRS R1/R2, LLIN) and close corrective actions.",
      "Verify M4 monthly consolidated report and attend DM&HO 12-Point District Review.",
    ],
  },
  dvbd_consultant: {
    level: "Level 7",
    title: "DVBD Consultant (District Technical Surveillance)",
    mandate:
      "District-wide IHIP M1–M4 analytics, 1–3–7 SLA audit, entomological intelligence, and capacity building across ASR District.",
    daily: [
      "Monitor district GIS foci, 1 km RRT alerts, and severe malaria / death audit escalations.",
      "Verify IHIP-NCVBDC & ABDM FHIR synchronization quality.",
    ],
    weekly: [
      "Audit 9-Point Supervisory Inspection scores and track open corrective actions across blocks.",
      "Coordinate ASHA & MPHW bilingual 2025 refresher training certifications.",
    ],
    monthly: [
      "Compile 12-Point Monthly District Review brief and 5-year seasonal trend stratification.",
      "Support non-punitive PHC composite ranking and technical mentoring visits.",
    ],
  },
  dmo: {
    level: "Level 7",
    title: "District Malaria Officer (DMO — District Program Head)",
    mandate:
      "End-to-end ASR District Malaria Elimination strategy, non-punitive PHC ranking, RRT deployment, and IRS/LLIN saturation.",
    daily: [
      "Command district RRT deployments on 1 km clusters and review all Open severe/death escalations within 24 hours.",
      "Monitor block-wise stockouts (RDT/ACT/PQ/IRS) and approve urgent indents.",
    ],
    weekly: [
      "Review 1–3–7 SLA compliance, missed habitations, and inter-state Odisha/Chhattisgarh cross-notifications.",
      "Lead supportive supervision field visits to high-API forest-fringe PHCs.",
    ],
    monthly: [
      "Chair technical review of Non-Punitive PHC Ranking Scorecard & 10-Role Staff KPIs.",
      "Prepare and print the 12-Point Monthly District Review brief for DM&HO and ITDA PO.",
    ],
  },
  dmho: {
    level: "Level 8",
    title: "DM&HO (District Medical & Health Officer)",
    mandate:
      "District administrative authority, inter-departmental ITDA PO / Collectorate convergence, statutory oversight, and zero-mortality accountability.",
    daily: [
      "Oversee any Malaria Death or Severe Malaria escalation and direct immediate Area Hospital / DH clinical audit.",
      "Approve critical logistics, spray equipment, and manpower vacancy indents.",
    ],
    weekly: [
      "Review district-wide Friday Dry Day compliance, RRT containment status, and stock readiness.",
      "Coordinate with ITDA PO Paderu for tribal hostel/ashram school LLIN & IRS saturation.",
    ],
    monthly: [
      "Chair the 12-Point Monthly District Malaria Elimination Review and sign off statutory briefs.",
      "Enforce corrective-action closure, CERT-In/DPDP governance, and ASR 2027 elimination milestones.",
    ],
  },
  state_ncvbdc: {
    level: "State",
    title: "State NCVBDC / MoHFW Oversight Officer",
    mandate:
      "State/National IHIP M1–M4 surveillance oversight, NFME 2030 elimination tracking, and cross-state border coordination.",
    daily: [
      "Monitor All-India & ASR District launch dashboards, RRT alerts, and severe case audits.",
    ],
    weekly: [
      "Review district 1–3–7 SLA adherence, IHIP/ABDM interoperability logs, and stock pipelines.",
    ],
    monthly: [
      "Evaluate 12-Point District Reviews, 5-year API reduction trends, and statutory CSV exports.",
    ],
  },
};

export function RoleDutiesDrawer({ open, session, onClose }: Props) {
  if (!open) return null;

  const spec = ROLE_DUTIES[session.role] ?? ROLE_DUTIES.phc_mo;

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby="duties-drawer-title"
      className="fixed inset-0 z-[1300] flex justify-end bg-black/50"
      onClick={onClose}
    >
      <div
        className="flex h-full w-full max-w-md flex-col overflow-hidden bg-white shadow-2xl"
        onClick={(e) => e.stopPropagation()}
      >
        {/* Pinned Header */}
        <div className="flex shrink-0 items-start justify-between gap-2 border-b-2 border-[#F7931E] bg-[#1B3A6B] px-4 py-3.5 text-white">
          <div className="min-w-0">
            <div className="flex items-center gap-1.5 text-[10.5px] font-extrabold uppercase tracking-wide text-[#F7931E]">
              <BookOpenCheck className="h-3.5 w-3.5" />
              <span>ASR Malaria Framework • {spec.level} SOP</span>
            </div>
            <h2 id="duties-drawer-title" className="mt-0.5 text-sm font-bold leading-snug">
              {spec.title}
            </h2>
            <p className="mt-0.5 truncate text-[11px] text-[#C9D3E3]">
              {session.user_name} • {session.sub_center}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close My Duties drawer"
            className="shrink-0 rounded bg-white/15 p-1.5 hover:bg-white/25"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        {/* Scrollable Body */}
        <div className="min-h-0 flex-1 space-y-4 overflow-y-auto p-4 text-xs">
          <div className="rounded border-l-4 border-[#138808] bg-[#F0FDF4] p-3">
            <div className="flex items-center gap-1.5 text-[11px] font-extrabold uppercase text-[#15803D]">
              <ShieldCheck className="h-3.5 w-3.5" />
              Accountability Mandate
            </div>
            <p className="mt-1 leading-relaxed text-[#14532D]">{spec.mandate}</p>
          </div>

          {(
            [
              ["Daily Duties", spec.daily, "border-[#1B3A6B]", "text-[#1B3A6B]"],
              ["Weekly Duties", spec.weekly, "border-[#F7931E]", "text-[#B45309]"],
              ["Monthly Duties", spec.monthly, "border-[#138808]", "text-[#15803D]"],
            ] as const
          ).map(([heading, list, borderCls, titleCls]) => (
            <section
              key={heading}
              className={`rounded border border-[#E2E8F0] border-t-4 ${borderCls} bg-[#FAFBFD] p-3`}
            >
              <div className={`mb-2 flex items-center gap-1.5 text-xs font-extrabold ${titleCls}`}>
                <CalendarClock className="h-3.5 w-3.5" />
                <span>{heading}</span>
              </div>
              <ul className="space-y-2">
                {list.map((item, idx) => (
                  <li key={idx} className="flex items-start gap-2 leading-snug text-[#1E293B]">
                    <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#138808]" />
                    <span>{item}</span>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </div>

        <div className="shrink-0 border-t border-[#E2E8F0] bg-[#F8FAFC] px-4 py-2.5 text-right">
          <button
            type="button"
            onClick={onClose}
            className="rounded bg-[#1B3A6B] px-4 py-1.5 text-xs font-bold text-white hover:bg-[#12284C]"
          >
            Close SOP
          </button>
        </div>
      </div>
    </div>
  );
}
