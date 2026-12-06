import {
  AlertTriangle,
  ArrowRight,
  CheckCircle2,
  FileUp,
  FolderOpen,
  ShieldAlert,
  Trash2,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { FactCategoryGroup } from "@/features/onboarding/FactCategoryGroup";
import { useProfile, useProfileMutations } from "@/hooks/useProfile";
import { cn } from "@/lib/utils";

const ROLE_OPTIONS = [
  "Backend / FastAPI Intern",
  "Full-Stack Engineer Intern",
  "AI / LLM Engineer Intern",
  "Frontend / React Intern",
  "Founding Engineer Intern",
];

const SECTOR_OPTIONS = [
  "AI",
  "Developer Tools",
  "B2B SaaS",
  "Fintech",
  "Healthtech",
  "Climate & DeepTech",
  "Consumer Tech",
];

const CITY_OPTIONS = [
  "Bengaluru",
  "Mumbai",
  "Delhi",
  "Gurugram",
  "Noida",
  "Chennai",
  "Hyderabad",
  "Pune",
  "Remote",
];

const STAGE_OPTIONS = ["Any early stage", "Pre-Seed", "Seed", "Series A"];

function toggleInArray(list: string[], value: string): string[] {
  return list.includes(value)
    ? list.filter((x) => x !== value)
    : [...list, value];
}

export function ProfilePage() {
  const navigate = useNavigate();
  const { data: profile, isLoading } = useProfile();
  const {
    uploadResume,
    loadSample,
    saveAnswers,
    addFact,
    updateFact,
    confirmProfile,
    deleteProfile,
  } = useProfileMutations();

  const fileInputRef = useRef<HTMLInputElement | null>(null);
  const [dragActive, setDragActive] = useState(false);
  const [bannerMsg, setBannerMsg] = useState<{
    tone: "ok" | "err";
    text: string;
  } | null>(null);

  // Questionnaire local form state synced when profile loads
  const [roles, setRoles] = useState<string[]>(["Backend / FastAPI Intern", "AI / LLM Engineer Intern"]);
  const [sectors, setSectors] = useState<string[]>(["AI", "Developer Tools", "B2B SaaS"]);
  const [cities, setCities] = useState<string[]>(["Bengaluru", "Remote"]);
  const [stagePref, setStagePref] = useState<string>("Any early stage");
  const [hometown, setHometown] = useState<string>("");
  const [hobbiesText, setHobbiesText] = useState<string>("");
  const [outsideText, setOutsideText] = useState<string>("");
  const [initializedForm, setInitializedForm] = useState(false);

  useEffect(() => {
    if (!profile || initializedForm) return;
    const ans = profile.fromAnswers;
    if (ans.targetRoles.length > 0) setRoles(ans.targetRoles.map((f) => f.text));
    if (ans.sectors.length > 0) setSectors(ans.sectors.map((f) => f.text));
    if (ans.cities.length > 0) setCities(ans.cities.map((f) => f.text));
    if (ans.stagePref) setStagePref(ans.stagePref.text);
    if (ans.hometown) setHometown(ans.hometown.text);
    if (ans.hobbies.length > 0) setHobbiesText(ans.hobbies.map((f) => f.text).join(", "));
    if (ans.outsideCollege.length > 0) {
      setOutsideText(ans.outsideCollege.map((f) => f.text).join("\n"));
    }
    setInitializedForm(true);
  }, [profile, initializedForm]);

  const handleFileChosen = async (file: File | undefined) => {
    if (!file) return;
    setBannerMsg(null);
    try {
      const res = await uploadResume.mutateAsync(file);
      setBannerMsg({
        tone: "ok",
        text: `Parsed ${res.resumeFilename} (${res.extractionMethod === "llm" ? "LLM structured" : "regex/heuristic fallback"}). Review below & confirm.`,
      });
    } catch (err) {
      setBannerMsg({
        tone: "err",
        text: err instanceof Error ? err.message : "Failed to parse resume.",
      });
    }
  };

  const handleSaveQuestionnaire = async (e: React.FormEvent) => {
    e.preventDefault();
    setBannerMsg(null);
    try {
      await saveAnswers.mutateAsync({
        targetRoles: roles,
        sectors,
        cities,
        stagePref: stagePref || null,
        hometown: hometown.trim() || null,
        hobbies: hobbiesText
          .split(/[,;]+/)
          .map((s) => s.trim())
          .filter(Boolean),
        outsideCollege: outsideText
          .split(/[\n;]+/)
          .map((s) => s.trim())
          .filter(Boolean),
      });
      setBannerMsg({
        tone: "ok",
        text: "Saved questionnaire answers. Review 'What we understood' below and click Confirm.",
      });
    } catch (err) {
      setBannerMsg({
        tone: "err",
        text: err instanceof Error ? err.message : "Could not save questionnaire.",
      });
    }
  };

  const handleConfirm = async () => {
    setBannerMsg(null);
    try {
      await confirmProfile.mutateAsync();
      setBannerMsg({
        tone: "ok",
        text: "Profile confirmed! Deterministic 100-point founder matching is now unlocked.",
      });
    } catch (err) {
      setBannerMsg({
        tone: "err",
        text: err instanceof Error ? err.message : "Confirmation failed.",
      });
    }
  };

  const handleDeleteAll = async () => {
    if (!window.confirm("Delete your stored CV text and all extracted profile facts?")) {
      return;
    }
    await deleteProfile.mutateAsync();
    setHometown("");
    setHobbiesText("");
    setOutsideText("");
    setBannerMsg({ tone: "ok", text: "Deleted stored CV and profile facts." });
  };

  if (isLoading) {
    return (
      <div className="space-y-4">
        <div className="h-20 animate-pulse rounded-xl bg-slate-200/70" />
        <div className="grid gap-6 lg:grid-cols-2">
          <div className="h-72 animate-pulse rounded-xl bg-slate-200/70" />
          <div className="h-72 animate-pulse rounded-xl bg-slate-200/70" />
        </div>
      </div>
    );
  }

  const res = profile?.fromResume;
  const ans = profile?.fromAnswers;

  return (
    <div className="mx-auto max-w-6xl space-y-6">
      {/* Top Confirmation Gate Banner */}
      <div
        className={cn(
          "flex flex-wrap items-center justify-between gap-4 rounded-xl border p-4",
          profile?.confirmed
            ? "border-emerald-200 bg-emerald-50/70"
            : "border-amber-200 bg-amber-50/80"
        )}
      >
        <div className="flex items-start gap-3">
          {profile?.confirmed ? (
            <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-emerald-700" />
          ) : (
            <ShieldAlert className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          )}
          <div>
            <h1 className="text-base font-semibold text-slate-900">
              {profile?.confirmed
                ? `Profile Confirmed · ${profile.activeFactCount} verified facts active`
                : "Your Background — Nothing is used for matching until you confirm"}
            </h1>
            <p className="mt-0.5 text-xs text-slate-600">
              {profile?.confirmed
                ? "Any edit to your CV or answers pauses personalization until you confirm again."
                : "Upload your CV, save your engineering preferences, inspect both columns below, then confirm."}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          {profile?.exists && (
            <Button
              variant="outline"
              size="sm"
              type="button"
              onClick={handleDeleteAll}
              disabled={deleteProfile.isPending}
              className="text-rose-700 hover:bg-rose-50"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Delete CV &amp; Profile
            </Button>
          )}
          {!profile?.confirmed ? (
            <Button
              type="button"
              onClick={handleConfirm}
              disabled={confirmProfile.isPending || (profile?.activeFactCount ?? 0) === 0}
            >
              <CheckCircle2 className="h-4 w-4" />
              {confirmProfile.isPending
                ? "Confirming..."
                : "Confirm facts & unlock matching"}
            </Button>
          ) : (
            <Button type="button" onClick={() => navigate("/people")}>
              View Ranked Founders
              <ArrowRight className="h-4 w-4" />
            </Button>
          )}
        </div>
      </div>

      {bannerMsg && (
        <div
          role="status"
          className={cn(
            "rounded-lg border px-4 py-2.5 text-sm",
            bannerMsg.tone === "ok"
              ? "border-teal-200 bg-teal-50 text-teal-900"
              : "border-rose-200 bg-rose-50 text-rose-800"
          )}
        >
          {bannerMsg.text}
        </div>
      )}

      {/* Step 1: Upload CV + Short Questionnaire */}
      <div className="grid gap-6 lg:grid-cols-12">
        <Card className="lg:col-span-5">
          <CardHeader>
            <CardTitle>1. Upload CV (PDF or DOCX)</CardTitle>
          </CardHeader>
          <CardContent className="space-y-4">
            <div
              onDragOver={(e) => {
                e.preventDefault();
                setDragActive(true);
              }}
              onDragLeave={() => setDragActive(false)}
              onDrop={(e) => {
                e.preventDefault();
                setDragActive(false);
                handleFileChosen(e.dataTransfer.files?.[0]);
              }}
              onClick={() => fileInputRef.current?.click()}
              className={cn(
                "flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed p-8 text-center transition-colors",
                dragActive
                  ? "border-teal-600 bg-teal-50/50"
                  : "border-slate-200 bg-slate-50/60 hover:border-teal-600/60 hover:bg-slate-50"
              )}
            >
              <FileUp className="h-8 w-8 text-teal-700" />
              <p className="mt-3 text-sm font-medium text-slate-900">
                {uploadResume.isPending
                  ? "Extracting structured facts..."
                  : "Drag & drop your CV here, or click to browse"}
              </p>
              <p className="mt-1 text-xs text-slate-500">
                PDF or DOCX up to 5 MB · Stored locally, never committed to Git
              </p>
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,.docx"
                className="hidden"
                onChange={(e) => handleFileChosen(e.target.files?.[0])}
              />
            </div>

            {profile?.resumeFilename && (
              <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                <span className="truncate font-medium text-slate-700">
                  Loaded: {profile.resumeFilename}
                </span>
                <Badge
                  variant={profile.extractionMethod === "llm" ? "emerald" : "amber"}
                >
                  {profile.extractionMethod === "llm"
                    ? "LLM Extracted"
                    : "Heuristic Fallback"}
                </Badge>
              </div>
            )}

            {profile?.extractionWarning && (
              <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
                <span>{profile.extractionWarning}</span>
              </div>
            )}

            {profile && profile.availableSamples.length > 0 && (
              <div className="space-y-2 rounded-lg border border-slate-200 bg-white p-3">
                <div className="flex items-center gap-1.5 text-xs font-medium text-slate-700">
                  <FolderOpen className="h-3.5 w-3.5 text-teal-700" />
                  <span>Detected in gitignored `/samples/` folder:</span>
                </div>
                <div className="flex flex-wrap gap-2">
                  {profile.availableSamples.map((sample) => (
                    <Button
                      key={sample}
                      size="sm"
                      variant="secondary"
                      type="button"
                      disabled={loadSample.isPending}
                      onClick={async () => {
                        setBannerMsg(null);
                        try {
                          await loadSample.mutateAsync(sample);
                          setBannerMsg({
                            tone: "ok",
                            text: `Loaded ${sample} from /samples/. Review below & confirm.`,
                          });
                        } catch (err) {
                          setBannerMsg({
                            tone: "err",
                            text: err instanceof Error ? err.message : "Failed to load sample.",
                          });
                        }
                      }}
                    >
                      Load {sample}
                    </Button>
                  ))}
                </div>
              </div>
            )}
          </CardContent>
        </Card>

        <Card className="lg:col-span-7">
          <CardHeader>
            <CardTitle>2. Short Engineering &amp; Startup Questionnaire</CardTitle>
          </CardHeader>
          <CardContent>
            <form onSubmit={handleSaveQuestionnaire} className="space-y-4">
              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Target Roles
                </label>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {ROLE_OPTIONS.map((role) => (
                    <button
                      key={role}
                      type="button"
                      onClick={() => setRoles((r) => toggleInArray(r, role))}
                      className={cn(
                        "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
                        roles.includes(role)
                          ? "border-teal-700 bg-teal-700 text-white"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      )}
                    >
                      {role}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Target Sectors
                </label>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {SECTOR_OPTIONS.map((sec) => (
                    <button
                      key={sec}
                      type="button"
                      onClick={() => setSectors((s) => toggleInArray(s, sec))}
                      className={cn(
                        "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
                        sectors.includes(sec)
                          ? "border-teal-700 bg-teal-700 text-white"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      )}
                    >
                      {sec}
                    </button>
                  ))}
                </div>
              </div>

              <div>
                <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Preferred Cities / Remote
                </label>
                <div className="mt-1.5 flex flex-wrap gap-1.5">
                  {CITY_OPTIONS.map((c) => (
                    <button
                      key={c}
                      type="button"
                      onClick={() => setCities((prev) => toggleInArray(prev, c))}
                      className={cn(
                        "rounded-full border px-3 py-1 text-xs font-medium transition-colors cursor-pointer",
                        cities.includes(c)
                          ? "border-teal-700 bg-teal-700 text-white"
                          : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      )}
                    >
                      {c}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <label
                    htmlFor="stagePref"
                    className="block text-xs font-semibold uppercase tracking-wider text-slate-500"
                  >
                    Startup Stage Preference
                  </label>
                  <select
                    id="stagePref"
                    value={stagePref}
                    onChange={(e) => setStagePref(e.target.value)}
                    className="mt-1.5 flex h-9 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-700"
                  >
                    {STAGE_OPTIONS.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>
                </div>

                <div>
                  <label
                    htmlFor="hometown"
                    className="block text-xs font-semibold uppercase tracking-wider text-slate-500"
                  >
                    Hometown
                  </label>
                  <Input
                    id="hometown"
                    value={hometown}
                    onChange={(e) => setHometown(e.target.value)}
                    placeholder="e.g. Pune, Jaipur, Kochi..."
                    className="mt-1.5"
                  />
                </div>
              </div>

              <div>
                <label
                  htmlFor="hobbies"
                  className="block text-xs font-semibold uppercase tracking-wider text-slate-500"
                >
                  Hobbies (comma-separated)
                </label>
                <Input
                  id="hobbies"
                  value={hobbiesText}
                  onChange={(e) => setHobbiesText(e.target.value)}
                  placeholder="e.g. Distance running, chess, indie hardware"
                  className="mt-1.5"
                />
              </div>

              <div>
                <label
                  htmlFor="outsideCollege"
                  className="block text-xs font-semibold uppercase tracking-wider text-slate-500"
                >
                  What you spend real time on outside college (one per line)
                </label>
                <textarea
                  id="outsideCollege"
                  rows={2}
                  value={outsideText}
                  onChange={(e) => setOutsideText(e.target.value)}
                  placeholder="e.g. Maintaining a FastAPI open-source CLI tool&#10;Organizing campus systems reading group"
                  className="mt-1.5 w-full rounded-lg border border-slate-200 bg-white px-3 py-2 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none focus:ring-2 focus:ring-teal-700"
                />
              </div>

              <div className="flex justify-end">
                <Button type="submit" variant="secondary" disabled={saveAnswers.isPending}>
                  {saveAnswers.isPending ? "Saving..." : "Save Questionnaire Answers"}
                </Button>
              </div>
            </form>
          </CardContent>
        </Card>
      </div>

      {/* Step 2: "What we understood" — Two Strictly Separate Sections */}
      <div>
        <div className="mb-3">
          <h2 className="text-lg font-semibold text-slate-900">What we understood</h2>
          <p className="text-xs text-slate-600">
            Facts parsed from your CV and facts from your answers are kept strictly separate.
            Edit, remove, or add facts—only active, confirmed facts can ever be used in matching or email drafts.
          </p>
        </div>

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Column A: From your CV */}
          <Card>
            <CardHeader className="border-b border-slate-100 pb-4">
              <div className="flex items-center justify-between">
                <CardTitle>From your CV</CardTitle>
                <Badge variant="neutral">
                  {profile?.resumeFilename || "No CV uploaded yet"}
                </Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4 pt-5">
              <FactCategoryGroup
                title="Education"
                section="fromResume"
                category="education"
                items={res?.education ?? []}
                placeholder="e.g. B.Tech CSE, IIT Delhi (2023-2027)"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Experience & Internships"
                section="fromResume"
                category="experience"
                items={res?.experience ?? []}
                placeholder="e.g. Backend Engineering Intern at Swiggy"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Projects"
                section="fromResume"
                category="projects"
                items={res?.projects ?? []}
                placeholder="e.g. Built async FastAPI + React RAG pipeline"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Technical Skills"
                section="fromResume"
                category="skills"
                items={res?.skills ?? []}
                placeholder="e.g. Python, FastAPI, React, TypeScript, LLM"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Awards & Achievements"
                section="fromResume"
                category="awards"
                items={res?.awards ?? []}
                placeholder="e.g. Smart India Hackathon Finalist"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="CV Interests"
                section="fromResume"
                category="interests"
                items={res?.interests ?? []}
                placeholder="e.g. Open-source developer tools"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
            </CardContent>
          </Card>

          {/* Column B: From your answers */}
          <Card>
            <CardHeader className="border-b border-slate-100 pb-4">
              <div className="flex items-center justify-between">
                <CardTitle>From your answers</CardTitle>
                <Badge variant="default">Questionnaire &amp; Manual</Badge>
              </div>
            </CardHeader>
            <CardContent className="space-y-4 pt-5">
              <FactCategoryGroup
                title="Target Roles"
                section="fromAnswers"
                category="targetRoles"
                items={ans?.targetRoles ?? []}
                placeholder="e.g. Backend / FastAPI Intern"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Target Sectors"
                section="fromAnswers"
                category="sectors"
                items={ans?.sectors ?? []}
                placeholder="e.g. Developer Tools"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Preferred Cities"
                section="fromAnswers"
                category="cities"
                items={ans?.cities ?? []}
                placeholder="e.g. Bengaluru"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Startup Stage Preference"
                section="fromAnswers"
                category="stagePref"
                items={ans?.stagePref ? [ans.stagePref] : []}
                placeholder="e.g. Seed"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Hometown"
                section="fromAnswers"
                category="hometown"
                items={ans?.hometown ? [ans.hometown] : []}
                placeholder="e.g. Mumbai"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Hobbies"
                section="fromAnswers"
                category="hobbies"
                items={ans?.hobbies ?? []}
                placeholder="e.g. Running"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
              <FactCategoryGroup
                title="Outside College"
                section="fromAnswers"
                category="outsideCollege"
                items={ans?.outsideCollege ?? []}
                placeholder="e.g. Building open-source Python tools"
                onAdd={(s, c, t) => addFact.mutate({ section: s, category: c, text: t })}
                onUpdate={(id, patch) => updateFact.mutate({ factId: id, patch })}
              />
            </CardContent>
          </Card>
        </div>
      </div>
    </div>
  );
}
