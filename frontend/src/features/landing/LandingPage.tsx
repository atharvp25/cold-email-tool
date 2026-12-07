import { ArrowRight, CheckCircle2, Database, FileCheck2, Shield } from "lucide-react";
import { Link } from "react-router-dom";
import { DemoModeBadge } from "@/components/badges/DemoModeBadge";
import { LogoMark } from "@/components/layout/LogoMark";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useHealth } from "@/hooks/useHealth";

const STEPS = [
  {
    step: "Step 01",
    title: "Confirm facts from your CV & goals",
    description:
      "Upload a PDF or DOCX resume and answer a short engineering preference prompt. Review, edit, or remove extracted facts before anything touches matching.",
    icon: FileCheck2,
  },
  {
    step: "Step 02",
    title: "Rank real Indian startup founders deterministically",
    description:
      "Every point out of 100 is explainable: sector overlap, FastAPI/React/LLM stack fit, shared college or past employer, city/stage fit, and source freshness.",
    icon: Database,
  },
  {
    step: "Step 03",
    title: "Draft grounded notes & test-send safely",
    description:
      "Drafts only cite approved fact IDs under 120 words with one specific startup hook. Backend DEMO_MODE redirects every send to your test inbox.",
    icon: Shield,
  },
] as const;

export function LandingPage() {
  const { data: health } = useHealth();

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="mx-auto flex max-w-6xl items-center justify-between px-6 py-5">
        <div className="flex items-center gap-3">
          <LogoMark className="h-9 w-9" />
          <span className="text-base font-semibold tracking-tight text-slate-900">
            FirstNote
          </span>
          <Badge variant="neutral">India Startup Edition</Badge>
        </div>
        <div className="flex items-center gap-3">
          {health && (
            <DemoModeBadge demoMode={health.demoMode} testEmail={health.testEmail} />
          )}
          <Link to="/people">
            <Button size="sm">Open Workspace</Button>
          </Link>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 pt-10 pb-20">
        <div className="grid items-center gap-10 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <Badge variant="default" className="mb-4">
              Zero hallucinated facts · Public-sourced Indian startups
            </Badge>
            <h1 className="text-4xl font-bold tracking-tight text-slate-900 sm:text-5xl">
              Write thoughtful first notes to Indian startup founders.
            </h1>
            <p className="mt-4 max-w-2xl text-lg leading-relaxed text-slate-600">
              Built for engineering students reaching out to early-stage founders in
              Bengaluru, Mumbai, NCR, Chennai, and Hyderabad—grounded strictly in your
              real CV and public startup pages.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/profile">
                <Button size="lg">
                  Try the demo
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/people">
                <Button variant="outline" size="lg">
                  Browse {health?.startupCount || 83} Indian Startups
                </Button>
              </Link>
            </div>
          </div>

          <div className="lg:col-span-5">
            <Card className="border-slate-200 bg-white p-5 shadow-sm">
              <div className="flex items-center justify-between border-b border-slate-100 pb-3">
                <span className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Live Workspace Preview
                </span>
                <Badge variant="emerald">92 / 100 Match</Badge>
              </div>
              <div className="mt-4 space-y-3 text-sm">
                <div className="rounded-lg border border-slate-100 bg-slate-50 p-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-slate-900">
                      Vansh Ramani · Founder/CTO at RamAIn
                    </span>
                    <Badge variant="default" className="text-[10px]">
                      Public · Inbox
                    </Badge>
                  </div>
                  <div className="mt-1 text-xs text-slate-600">
                    Bengaluru · Pre-Seed · AI &amp; B2B SaaS · Source: YC Directory
                  </div>
                </div>
                <div className="rounded-lg border border-teal-100 bg-teal-50/60 p-3 text-xs leading-relaxed text-slate-700">
                  <span className="font-semibold text-teal-900">Grounded Preview:</span>{" "}
                  “Hi Vansh, I saw{" "}
                  <mark className="rounded bg-teal-200/80 px-1 font-medium text-teal-950">
                    RamAIn
                  </mark>
                  ’s autonomous{" "}
                  <mark className="rounded bg-teal-200/80 px-1 font-medium text-teal-950">
                    AI agents
                  </mark>{" "}
                  and built a{" "}
                  <mark className="rounded bg-teal-200/80 px-1 font-medium text-teal-950">
                    FastAPI + React
                  </mark>{" "}
                  workflow—open to a 15-min chat?”
                </div>
                <div className="flex items-center gap-2 text-xs text-slate-500">
                  <CheckCircle2 className="h-4 w-4 text-teal-700" />
                  <span>Works with Groq free tier, local Ollama, or zero-key templates</span>
                </div>
              </div>
            </Card>
          </div>
        </div>

        <section className="mt-16 grid gap-6 md:grid-cols-3" aria-label="How FirstNote works">
          {STEPS.map(({ step, title, description, icon: Icon }) => (
            <Card key={step}>
              <CardHeader>
                <div className="mb-2 flex items-center justify-between">
                  <span className="text-xs font-semibold text-teal-700">{step}</span>
                  <Icon className="h-5 w-5 text-teal-700" />
                </div>
                <CardTitle>{title}</CardTitle>
              </CardHeader>
              <CardContent>
                <p className="text-sm leading-relaxed text-slate-600">{description}</p>
              </CardContent>
            </Card>
          ))}
        </section>
      </main>
    </div>
  );
}

