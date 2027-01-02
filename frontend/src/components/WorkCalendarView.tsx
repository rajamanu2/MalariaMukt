import { useEffect, useState } from "react";
import { AlertTriangle, Bell, CalendarDays, CheckCircle2, Clock, Plus } from "lucide-react";
import { api, AuthSession, RoleInfo, WorkCalendarResponse, WorkCalendarTask } from "../api";

interface Props {
  district?: string;
  session: AuthSession;
  onTasksChanged?: () => void;
}

const ASR_BLOCKS = ["Paderu", "Chintapalli", "Araku Valley", "Rampachodavaram", "Maredumilli", "G. Madugula"];

const STATUS_BADGE: Record<string, string> = {
  Pending: "bg-[#FEF3C7] text-[#92400E]",
  "In Progress": "bg-[#E0F2FE] text-[#0369A1]",
  Completed: "bg-[#DCFCE7] text-[#15803D]",
  Overdue: "bg-[#FEE2E2] text-[#BA1A1A]",
};

const PRIORITY_BADGE: Record<string, string> = {
  Normal: "bg-[#F1F5F9] text-[#475569]",
  High: "bg-[#FFEDD5] text-[#C2410C]",
  Critical: "bg-[#FEE2E2] text-[#BA1A1A]",
};

export function WorkCalendarView({ district, session, onTasksChanged }: Props) {
  const [roles, setRoles] = useState<RoleInfo[]>([]);
  const [selectedRole, setSelectedRole] = useState<string>(
    session.role === "state_ncvbdc" ? "all" : session.role
  );
  const [cadenceTab, setCadenceTab] = useState<"ALL" | "Daily" | "Weekly" | "Monthly">("ALL");
  const [data, setData] = useState<WorkCalendarResponse | null>(null);
  const [showCreate, setShowCreate] = useState(false);
  const [busyId, setBusyId] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState("");

  // New task form
  const [newRole, setNewRole] = useState(session.role === "state_ncvbdc" ? "asha" : session.role);
  const [newCadence, setNewCadence] = useState<"Daily" | "Weekly" | "Monthly">("Weekly");
  const [newTitle, setNewTitle] = useState("");
  const [newDesc, setNewDesc] = useState("");
  const [newHint, setNewHint] = useState("Every Friday (Dry Day)");
  const [newDue, setNewDue] = useState(() => new Date().toISOString().slice(0, 10));
  const [newBlock, setNewBlock] = useState(
    ASR_BLOCKS.includes(session.block) ? session.block : "Paderu"
  );
  const [newPriority, setNewPriority] = useState<"Normal" | "High" | "Critical">("High");

  useEffect(() => {
    api
      .listRoles()
      .then((res) => setRoles(res.roles.filter((r) => r.role !== "citizen")))
      .catch(() => {});
  }, []);

  const loadCalendar = async () => {
    setError("");
    try {
      const res = await api.getWorkCalendar({
        role: selectedRole,
        cadence: cadenceTab === "ALL" ? undefined : cadenceTab,
        district,
      });
      setData(res);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load work calendar");
    }
  };

  useEffect(() => {
    loadCalendar();
  }, [selectedRole, cadenceTab, district]);

  const handleStatusUpdate = async (
    task: WorkCalendarTask,
    status: "In Progress" | "Completed"
  ) => {
    setBusyId(task.id);
    setError("");
    try {
      await api.updateCalendarTask(task.id, {
        status,
        completed_by: session.user_name,
      });
      await loadCalendar();
      onTasksChanged?.();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to update task");
    } finally {
      setBusyId(null);
    }
  };

  const handleCreateTask = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim()) return;
    setCreating(true);
    setError("");
    try {
      await api.createCalendarTask({
        role: newRole,
        cadence: newCadence,
        title: newTitle.trim(),
        description: newDesc.trim(),
        scheduled_day_hint: newHint.trim(),
        due_date: newDue,
        district: district || "Alluri Sitharama Raju",
        block: newBlock,
        sub_center: session.sub_center || "",
        status: "Pending",
        priority: newPriority,
      });
      setNewTitle("");
      setNewDesc("");
      setShowCreate(false);
      await loadCalendar();
      onTasksChanged?.();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to create task");
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-4">
      {/* Header & Role Filter */}
      <div className="gov-card rounded border border-[#E2E8F0] bg-white p-4 shadow-xs">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex items-center gap-2.5">
            <CalendarDays className="h-5 w-5 text-[#1B3A6B]" />
            <div>
              <h2 className="text-base font-bold text-[#0F172A]">
                Role Daily / Weekly / Monthly Work Calendar &amp; Pending Alerts
              </h2>
              <p className="text-xs text-[#475569]">
                Accountability schedule for all 10 ASR staff roles — Friday Dry Day, fortnightly ACD, 1–3–7 &amp; 9-point checks
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <select
              aria-label="Select Role Calendar"
              value={selectedRole}
              onChange={(e) => {
                setSelectedRole(e.target.value);
                if (e.target.value !== "all") setNewRole(e.target.value);
              }}
              className="rounded border border-[#94A3B8] bg-white px-3 py-1.5 text-xs font-semibold text-[#1B3A6B]"
            >
              <option value="all">All 10 ASR Staff Roles</option>
              {roles.map((r) => (
                <option key={r.role} value={r.role}>
                  L{r.level} · {r.title}
                </option>
              ))}
            </select>

            <button
              type="button"
              onClick={() => setShowCreate((s) => !s)}
              className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 text-xs font-bold text-white hover:bg-[#0F6B06]"
            >
              <Plus className="h-3.5 w-3.5" />
              {showCreate ? "Close Form" : "Add Calendar Task"}
            </button>
          </div>
        </div>

        {/* Cadence Tabs */}
        <div className="mt-4 flex flex-wrap items-center justify-between gap-2 border-t border-[#F1F5F9] pt-3">
          <div className="flex flex-wrap gap-2">
            {(["ALL", "Daily", "Weekly", "Monthly"] as const).map((tab) => {
              const count =
                tab === "ALL"
                  ? (data?.cadence_summary?.Daily ?? 0) +
                    (data?.cadence_summary?.Weekly ?? 0) +
                    (data?.cadence_summary?.Monthly ?? 0)
                  : data?.cadence_summary?.[tab] ?? 0;
              return (
                <button
                  key={tab}
                  type="button"
                  onClick={() => setCadenceTab(tab)}
                  className={`rounded-lg px-3.5 py-1.5 text-xs font-bold transition-colors ${
                    cadenceTab === tab
                      ? "bg-[#1B3A6B] text-white"
                      : "border border-[#CBD5E1] bg-[#F8FAFC] text-[#334155] hover:bg-white"
                  }`}
                >
                  {tab === "ALL" ? "All Cadences" : tab} ({count})
                </button>
              );
            })}
          </div>

          {data && (
            <div className="flex items-center gap-2 text-xs">
              <span className="inline-flex items-center gap-1 rounded-full bg-[#FEF3C7] px-2.5 py-1 font-bold text-[#92400E]">
                <Bell className="h-3.5 w-3.5" /> {data.pending_alerts_count} Pending
              </span>
              {data.overdue_count > 0 && (
                <span className="inline-flex items-center gap-1 rounded-full bg-[#FEE2E2] px-2.5 py-1 font-bold text-[#BA1A1A]">
                  <AlertTriangle className="h-3.5 w-3.5" /> {data.overdue_count} Overdue
                </span>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Pending / Overdue Alert Banner */}
      {data && data.alerts.length > 0 && (
        <div className="rounded border-l-4 border-[#D97706] bg-[#FFFBEB] p-3.5 text-xs">
          <div className="flex items-center gap-2 font-bold text-[#92400E]">
            <AlertTriangle className="h-4 w-4 text-[#D97706]" />
            High-Priority &amp; Overdue Work Calendar Alerts ({data.alerts.length})
          </div>
          <div className="mt-2 grid grid-cols-1 gap-2 md:grid-cols-2">
            {data.alerts.map((a) => (
              <div
                key={a.task_id}
                className="flex items-center justify-between gap-2 rounded border border-[#FDE68A] bg-white px-3 py-2"
              >
                <div className="min-w-0">
                  <div className="truncate font-bold text-[#0F172A]">{a.title}</div>
                  <div className="text-[11px] text-[#64748B]">
                    {a.role.toUpperCase()} • {a.cadence} • Due {a.due_date} • {a.block}
                  </div>
                </div>
                <span
                  className={`shrink-0 rounded-full px-2 py-0.5 text-[10px] font-bold ${
                    STATUS_BADGE[a.status] ?? "bg-[#FEE2E2] text-[#BA1A1A]"
                  }`}
                >
                  {a.status}
                </span>
              </div>
            ))}
          </div>
        </div>
      )}

      {error && (
        <div className="rounded border-l-4 border-[#C0392B] bg-[#FDEDEC] p-3 text-xs font-semibold text-[#922B21]">
          {error}
        </div>
      )}

      {/* Create Task Form */}
      {showCreate && (
        <form
          onSubmit={handleCreateTask}
          className="gov-card space-y-3 rounded border-2 border-[#1B3A6B] bg-white p-4 text-xs shadow-sm"
        >
          <div className="font-bold text-[#1B3A6B]">Schedule New Role Work Calendar Task</div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-4">
            <select
              aria-label="Task Role"
              value={newRole}
              onChange={(e) => setNewRole(e.target.value)}
              className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
            >
              {roles.map((r) => (
                <option key={r.role} value={r.role}>
                  L{r.level} · {r.title}
                </option>
              ))}
            </select>
            <select
              aria-label="Task Cadence"
              value={newCadence}
              onChange={(e) => setNewCadence(e.target.value as "Daily" | "Weekly" | "Monthly")}
              className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
            >
              <option value="Daily">Daily</option>
              <option value="Weekly">Weekly</option>
              <option value="Monthly">Monthly</option>
            </select>
            <select
              aria-label="Task Block"
              value={newBlock}
              onChange={(e) => setNewBlock(e.target.value)}
              className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
            >
              {ASR_BLOCKS.map((b) => (
                <option key={b}>{b}</option>
              ))}
            </select>
            <select
              aria-label="Task Priority"
              value={newPriority}
              onChange={(e) => setNewPriority(e.target.value as "Normal" | "High" | "Critical")}
              className="rounded border border-[#B8C3D4] bg-white px-2.5 py-1.5"
            >
              <option value="Normal">Normal Priority</option>
              <option value="High">High Priority</option>
              <option value="Critical">Critical Priority</option>
            </select>
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-3">
            <input
              required
              placeholder="Task Title (e.g. Friday Dry Day & VC1 Survey)"
              value={newTitle}
              onChange={(e) => setNewTitle(e.target.value)}
              className="rounded border border-[#B8C3D4] px-2.5 py-1.5 sm:col-span-2"
            />
            <input
              type="date"
              value={newDue}
              onChange={(e) => setNewDue(e.target.value)}
              className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
            />
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2">
            <input
              placeholder="Schedule Hint (e.g. Every Friday (Dry Day) / Fortnightly 1st & 15th)"
              value={newHint}
              onChange={(e) => setNewHint(e.target.value)}
              className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
            />
            <input
              placeholder="Action details / deliverables"
              value={newDesc}
              onChange={(e) => setNewDesc(e.target.value)}
              className="rounded border border-[#B8C3D4] px-2.5 py-1.5"
            />
          </div>
          <div className="flex justify-end">
            <button
              type="submit"
              disabled={creating}
              className="rounded bg-[#1B3A6B] px-4 py-1.5 font-bold text-white hover:bg-[#12284C] disabled:opacity-50"
            >
              {creating ? "Creating…" : "Save Task"}
            </button>
          </div>
        </form>
      )}

      {/* Task Cards */}
      <div className="space-y-2.5">
        {data?.tasks.length === 0 && (
          <div className="gov-card rounded border border-[#E2E8F0] bg-white p-6 text-center text-xs text-[#64748B]">
            No work calendar tasks match the selected role/cadence filter.
          </div>
        )}
        {data?.tasks.map((task) => (
          <article
            key={task.id}
            className="gov-card flex flex-wrap items-center justify-between gap-3 rounded border border-[#E2E8F0] bg-white p-4 text-xs shadow-xs"
          >
            <div className="min-w-0 flex-1 space-y-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="rounded bg-[#1B3A6B] px-2 py-0.5 text-[10px] font-bold text-white">
                  {task.cadence}
                </span>
                <span className="rounded bg-[#E8EEF7] px-2 py-0.5 text-[10px] font-bold uppercase text-[#1B3A6B]">
                  {task.role}
                </span>
                <span
                  className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                    STATUS_BADGE[task.status] ?? "bg-[#F1F5F9] text-[#334155]"
                  }`}
                >
                  {task.status}
                </span>
                <span
                  className={`rounded-full px-2 py-0.5 text-[10px] font-bold ${
                    PRIORITY_BADGE[task.priority] ?? "bg-[#F1F5F9]"
                  }`}
                >
                  {task.priority}
                </span>
              </div>
              <div className="text-[13px] font-bold text-[#0F172A]">{task.title}</div>
              {task.description && <p className="text-[#475569]">{task.description}</p>}
              <div className="flex flex-wrap items-center gap-3 text-[11px] text-[#64748B]">
                <span>
                  <Clock className="mr-1 inline h-3 w-3" />
                  Due: <strong>{task.due_date}</strong>
                </span>
                {task.scheduled_day_hint && <span>Schedule: {task.scheduled_day_hint}</span>}
                <span>
                  {task.block}
                  {task.sub_center ? ` • ${task.sub_center}` : ""}
                </span>
                {task.completed_by && (
                  <span className="font-semibold text-[#15803D]">
                    Completed by {task.completed_by}
                  </span>
                )}
              </div>
            </div>

            <div className="flex shrink-0 items-center gap-2">
              {task.status !== "In Progress" && task.status !== "Completed" && (
                <button
                  type="button"
                  disabled={busyId === task.id}
                  onClick={() => handleStatusUpdate(task, "In Progress")}
                  className="rounded border border-[#0369A1] px-2.5 py-1.5 font-bold text-[#0369A1] hover:bg-[#E0F2FE] disabled:opacity-50"
                >
                  In Progress
                </button>
              )}
              {task.status !== "Completed" && (
                <button
                  type="button"
                  disabled={busyId === task.id}
                  onClick={() => handleStatusUpdate(task, "Completed")}
                  className="inline-flex items-center gap-1 rounded bg-[#138808] px-3 py-1.5 font-bold text-white hover:bg-[#0F6B06] disabled:opacity-50"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" /> Complete
                </button>
              )}
            </div>
          </article>
        ))}
      </div>
    </div>
  );
}
