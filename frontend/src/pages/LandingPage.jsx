import { useState } from 'react'
import { Link } from 'react-router-dom'
import {
  AlertTriangle,
  ArrowRight,
  BarChart3,
  CheckCircle2,
  Code2,
  FileSpreadsheet,
  FileText,
  FolderArchive,
  Gauge,
  HelpCircle,
  Layers,
  LayoutDashboard,
  Menu,
  ShieldCheck,
  Sparkles,
  X,
} from 'lucide-react'
import Button from '../components/ui/Button'

export default function LandingPage() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false)

  return (
    <div className="min-h-screen bg-ink-950 text-ink-100 selection:bg-iris-500/30 selection:text-iris-200">
      {/* Top Navigation for Landing Page (No workspace sidebar) */}
      <header className="sticky top-0 z-50 border-b border-ink-800/80 bg-ink-950/85 backdrop-blur-md">
        <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6 lg:px-8">
          {/* Logo & Branding */}
          <Link to="/" className="flex items-center gap-3 transition-opacity hover:opacity-90">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-iris-400 text-ink-950 shadow-sm shadow-iris-500/30">
              <Layers className="h-5 w-5" aria-hidden="true" />
            </div>
            <div className="leading-tight">
              <span className="text-sm font-bold tracking-tight text-ink-50">
                Software Intelligence Workbench
              </span>
              <span className="block text-[11px] font-medium text-ink-400">
                Code Analytics & Defect Risk Screening
              </span>
            </div>
          </Link>

          {/* Desktop Navigation Links */}
          <nav className="hidden items-center gap-6 text-xs font-medium text-ink-300 md:flex">
            <a href="#capabilities" className="transition-colors hover:text-ink-50">
              Capabilities
            </a>
            <a href="#paths" className="transition-colors hover:text-ink-50">
              Two Analysis Paths
            </a>
            <a href="#workflow" className="transition-colors hover:text-ink-50">
              How It Works
            </a>
            <a href="#responsible-analysis" className="transition-colors hover:text-ink-50">
              Responsible Analysis
            </a>
          </nav>

          {/* Desktop Actions */}
          <div className="hidden items-center gap-3 md:flex">
            <Link
              to="/projects"
              className="text-xs font-semibold text-ink-300 transition-colors hover:text-ink-50"
            >
              Analyze Project
            </Link>
            <Link to="/dashboard">
              <Button variant="primary" icon={ArrowRight}>
                Enter Workspace
              </Button>
            </Link>
          </div>

          {/* Mobile Menu Button */}
          <div className="flex items-center gap-2 md:hidden">
            <Link to="/dashboard">
              <Button variant="primary" size="sm">
                Workspace
              </Button>
            </Link>
            <button
              type="button"
              onClick={() => setMobileMenuOpen(!mobileMenuOpen)}
              className="rounded-lg border border-ink-800 p-1.5 text-ink-300 hover:bg-ink-900 hover:text-ink-50"
              aria-label="Toggle navigation"
            >
              {mobileMenuOpen ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            </button>
          </div>
        </div>

        {/* Mobile Dropdown */}
        {mobileMenuOpen && (
          <div className="border-b border-ink-800 bg-ink-900/95 px-4 py-4 md:hidden">
            <div className="flex flex-col gap-3 text-xs font-medium text-ink-300">
              <a
                href="#capabilities"
                onClick={() => setMobileMenuOpen(false)}
                className="py-1 hover:text-ink-50"
              >
                Capabilities
              </a>
              <a
                href="#paths"
                onClick={() => setMobileMenuOpen(false)}
                className="py-1 hover:text-ink-50"
              >
                Two Analysis Paths
              </a>
              <a
                href="#workflow"
                onClick={() => setMobileMenuOpen(false)}
                className="py-1 hover:text-ink-50"
              >
                How It Works
              </a>
              <a
                href="#responsible-analysis"
                onClick={() => setMobileMenuOpen(false)}
                className="py-1 hover:text-ink-50"
              >
                Responsible Analysis
              </a>
              <div className="border-t border-ink-800 pt-3">
                <Link
                  to="/dashboard"
                  onClick={() => setMobileMenuOpen(false)}
                  className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-iris-500 py-2 font-semibold text-white"
                >
                  Enter Workspace <ArrowRight className="h-4 w-4" />
                </Link>
              </div>
            </div>
          </div>
        )}
      </header>

      {/* Main Content */}
      <main className="mx-auto max-w-7xl space-y-20 px-4 py-10 sm:px-6 lg:px-8 lg:py-16">
        {/* Section 1: Hero */}
        <section className="relative overflow-hidden rounded-3xl border border-ink-800 bg-gradient-to-b from-ink-900/90 via-ink-950 to-ink-950 p-8 sm:p-12 lg:p-16 shadow-2xl">
          <div className="absolute -right-20 -top-20 h-80 w-80 rounded-full bg-iris-500/10 blur-3xl pointer-events-none" />
          <div className="absolute -left-20 -bottom-20 h-80 w-80 rounded-full bg-indigo-600/10 blur-3xl pointer-events-none" />

          <div className="relative mx-auto max-w-3xl text-center space-y-6">
            <div className="inline-flex items-center gap-2 rounded-full border border-iris-500/30 bg-iris-500/10 px-3.5 py-1 text-xs font-semibold text-iris-300">
              <Sparkles className="h-3.5 w-3.5" />
              Software Engineering Quality & Intelligence
            </div>

            <h1 className="text-3xl font-extrabold tracking-tight text-ink-50 sm:text-5xl lg:text-6xl">
              Understand Code Complexity.{' '}
              <span className="block bg-gradient-to-r from-iris-300 via-iris-400 to-indigo-300 bg-clip-text text-transparent">
                Screen Defect Risk with Precision.
              </span>
            </h1>

            <p className="mx-auto max-w-2xl text-sm leading-relaxed text-ink-300 sm:text-base">
              A dedicated software project analytics workbench. Inspect code complexity in Java and Python
              repositories, screen defect risks across compatible software metric datasets using machine
              learning, and generate comprehensive audit reports.
            </p>

            {/* Hero CTAs */}
            <div className="flex flex-wrap items-center justify-center gap-3 pt-2">
              <Link to="/dashboard">
                <Button variant="primary" icon={LayoutDashboard}>
                  Launch Analytics Dashboard
                </Button>
              </Link>
              <Link to="/projects">
                <Button variant="secondary" icon={FolderArchive}>
                  Analyze a Project
                </Button>
              </Link>
              <Link to="/analysis">
                <Button variant="secondary" icon={FileSpreadsheet}>
                  Screen a Dataset
                </Button>
              </Link>
            </div>

            {/* Value Highlights Pill Row */}
            <div className="flex flex-wrap items-center justify-center gap-2 pt-6 text-xs text-ink-400">
              <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-800 bg-ink-900/60 px-3 py-1">
                <CheckCircle2 className="h-3.5 w-3.5 text-iris-400" /> Java & Python Source Archives
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-800 bg-ink-900/60 px-3 py-1">
                <CheckCircle2 className="h-3.5 w-3.5 text-iris-400" /> Tabular Defect Risk Screening
              </span>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-ink-800 bg-ink-900/60 px-3 py-1">
                <CheckCircle2 className="h-3.5 w-3.5 text-iris-400" /> Export CSV, JSON & PDF Reports
              </span>
            </div>
          </div>
        </section>

        {/* Section 2: Four Core Capabilities */}
        <section id="capabilities" className="space-y-8 scroll-mt-20">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-iris-400">
              <Layers className="h-4 w-4" /> Comprehensive Toolset
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-ink-50 sm:text-3xl">
              Everything Needed for Software Health Audits
            </h2>
            <p className="mx-auto max-w-2xl text-xs text-ink-400 sm:text-sm">
              From static codebase architecture parsing to machine learning-assisted risk screening,
              built to give engineering teams clarity.
            </p>
          </div>

          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {/* Capability 1: Code Insights */}
            <div className="group rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-4 transition-all hover:border-iris-500/40 hover:bg-ink-900/70">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-iris-500/10 text-iris-400 transition-colors group-hover:bg-iris-500/20">
                <Code2 className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-iris-400">
                  Source Analysis
                </span>
                <h3 className="text-base font-bold text-ink-100">Code Insights</h3>
              </div>
              <p className="text-xs leading-relaxed text-ink-400">
                Extract structural metrics from raw Java and Python projects. Measure lines of code,
                class coupling, inheritance depth, and branching complexity across every module.
              </p>
              <ul className="space-y-1.5 border-t border-ink-800/80 pt-3 text-xs text-ink-300">
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Cyclomatic branching complexity
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Inheritance depth & coupling
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Class & method counts
                </li>
              </ul>
            </div>

            {/* Capability 2: Project Overview */}
            <div className="group rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-4 transition-all hover:border-iris-500/40 hover:bg-ink-900/70">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-indigo-500/10 text-indigo-400 transition-colors group-hover:bg-indigo-500/20">
                <BarChart3 className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-indigo-400">
                  Portfolio Hub
                </span>
                <h3 className="text-base font-bold text-ink-100">Project Overview</h3>
              </div>
              <p className="text-xs leading-relaxed text-ink-400">
                Manage your software repository portfolio from a unified dashboard. Monitor scan statuses,
                track historical scans, and spotlight high-complexity code hotspots.
              </p>
              <ul className="space-y-1.5 border-t border-ink-800/80 pt-3 text-xs text-ink-300">
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400" /> High-complexity radar ranking
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400" /> Project scan histories
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-indigo-400" /> Multi-language indicators
                </li>
              </ul>
            </div>

            {/* Capability 3: Risk Screening */}
            <div className="group rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-4 transition-all hover:border-emerald-500/40 hover:bg-ink-900/70">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400 transition-colors group-hover:bg-emerald-500/20">
                <Gauge className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-emerald-400">
                  Machine Learning
                </span>
                <h3 className="text-base font-bold text-ink-100">Risk Screening</h3>
              </div>
              <p className="text-xs leading-relaxed text-ink-400">
                Screen compatible tabular datasets with trained machine learning models. Stratify software
                modules into high- and low-risk categories to focus code review and testing efforts.
              </p>
              <ul className="space-y-1.5 border-t border-ink-800/80 pt-3 text-xs text-ink-300">
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Batch CSV dataset analysis
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Probability-based risk tiering
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" /> Single-module test predictor
                </li>
              </ul>
            </div>

            {/* Capability 4: Reports & Exports */}
            <div className="group rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-4 transition-all hover:border-iris-500/40 hover:bg-ink-900/70">
              <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-iris-500/10 text-iris-400 transition-colors group-hover:bg-iris-500/20">
                <FileText className="h-6 w-6" />
              </div>
              <div className="space-y-1">
                <span className="text-[11px] font-semibold uppercase tracking-wider text-iris-400">
                  Deliverables
                </span>
                <h3 className="text-base font-bold text-ink-100">Reports & Exports</h3>
              </div>
              <p className="text-xs leading-relaxed text-ink-400">
                Generate clean, professional deliverables for peer reviews and audits. Export full
                metrics to CSV or JSON, or print an executive summary directly from the browser.
              </p>
              <ul className="space-y-1.5 border-t border-ink-800/80 pt-3 text-xs text-ink-300">
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Granular module-level CSV export
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Structured JSON audit bundles
                </li>
                <li className="flex items-center gap-2">
                  <span className="h-1.5 w-1.5 rounded-full bg-iris-400" /> Formatted print-to-PDF reports
                </li>
              </ul>
            </div>
          </div>
        </section>

        {/* Section 3: Two Clear Paths */}
        <section id="paths" className="space-y-8 scroll-mt-20">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-iris-400">
              <Sparkles className="h-4 w-4" /> Tailored Journeys
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-ink-50 sm:text-3xl">
              Two Clear Paths for Your Engineering Workflow
            </h2>
            <p className="mx-auto max-w-2xl text-xs text-ink-400 sm:text-sm">
              Choose the path that matches what you have today: a project source codebase or a compatible
              metrics dataset ready for risk screening.
            </p>
          </div>

          <div className="grid gap-8 lg:grid-cols-2">
            {/* Path 1: Analyze a Project */}
            <div className="flex flex-col justify-between rounded-2xl border border-ink-800 bg-gradient-to-b from-ink-900/80 to-ink-950 p-6 sm:p-8 shadow-sm transition-all hover:border-ink-700">
              <div className="space-y-5">
                <div className="flex items-center justify-between">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-iris-500/10 text-iris-300">
                    <FolderArchive className="h-6 w-6" />
                  </div>
                  <span className="rounded-full border border-iris-500/30 bg-iris-500/10 px-3 py-1 text-xs font-semibold text-iris-300">
                    Source Code Archive
                  </span>
                </div>

                <div>
                  <h3 className="text-xl font-bold text-ink-50">
                    Analyze a Java or Python Project
                  </h3>
                  <p className="mt-2 text-xs leading-relaxed text-ink-300 sm:text-sm">
                    Upload a ZIP archive of your source repository. The system automatically inspects your codebase,
                    extracts structural metrics across classes and methods, and compiles an architectural profile.
                  </p>
                </div>

                {/* Workflow steps for Path 1 */}
                <div className="space-y-3 rounded-xl border border-ink-800/80 bg-ink-950/60 p-4 text-xs">
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-iris-500/20 text-[10px] font-bold text-iris-300 shrink-0 mt-0.5">
                      1
                    </span>
                    <div>
                      <strong className="text-ink-200">Upload Project Archive:</strong> Select a valid Java or Python ZIP file through the project intake form.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-iris-500/20 text-[10px] font-bold text-iris-300 shrink-0 mt-0.5">
                      2
                    </span>
                    <div>
                      <strong className="text-ink-200">Automatic Code Parsing:</strong> The platform extracts files, measures lines of code, and calculates method branching.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-iris-500/20 text-[10px] font-bold text-iris-300 shrink-0 mt-0.5">
                      3
                    </span>
                    <div>
                      <strong className="text-ink-200">Explore Metrics & Radar:</strong> View classes ordered by complexity, examine module details, and identify maintenance priorities.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-iris-500/20 text-[10px] font-bold text-iris-300 shrink-0 mt-0.5">
                      4
                    </span>
                    <div>
                      <strong className="text-ink-200">Export Structured Reports:</strong> Download complete metric tables in CSV, JSON, or format an executive PDF.
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-6 pt-4 border-t border-ink-800/60 flex items-center justify-between">
                <Link to="/projects">
                  <Button variant="primary" icon={ArrowRight}>
                    Upload Project Archive
                  </Button>
                </Link>
                <span className="text-[11px] text-ink-500">Java (.java) & Python (.py)</span>
              </div>
            </div>

            {/* Path 2: Screen a Dataset */}
            <div className="flex flex-col justify-between rounded-2xl border border-ink-800 bg-gradient-to-b from-ink-900/80 to-ink-950 p-6 sm:p-8 shadow-sm transition-all hover:border-ink-700">
              <div className="space-y-5">
                <div className="flex items-center justify-between">
                  <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-emerald-500/10 text-emerald-400">
                    <FileSpreadsheet className="h-6 w-6" />
                  </div>
                  <span className="rounded-full border border-emerald-500/30 bg-emerald-500/10 px-3 py-1 text-xs font-semibold text-emerald-400">
                    Tabular Metrics CSV
                  </span>
                </div>

                <div>
                  <h3 className="text-xl font-bold text-ink-50">
                    Screen a Compatible Dataset
                  </h3>
                  <p className="mt-2 text-xs leading-relaxed text-ink-300 sm:text-sm">
                    Upload a compatible CSV dataset of software engineering metrics. The platform runs machine learning
                    screening to estimate defect risk across modules and highlight components for targeted code review.
                  </p>
                </div>

                {/* Workflow steps for Path 2 */}
                <div className="space-y-3 rounded-xl border border-ink-800/80 bg-ink-950/60 p-4 text-xs">
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/20 text-[10px] font-bold text-emerald-400 shrink-0 mt-0.5">
                      1
                    </span>
                    <div>
                      <strong className="text-ink-200">Upload Formatted CSV:</strong> Provide a dataset matching standard object-oriented software metric columns.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/20 text-[10px] font-bold text-emerald-400 shrink-0 mt-0.5">
                      2
                    </span>
                    <div>
                      <strong className="text-ink-200">Machine Learning Scoring:</strong> The model evaluates each row and generates calibrated defect-risk probabilities.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/20 text-[10px] font-bold text-emerald-400 shrink-0 mt-0.5">
                      3
                    </span>
                    <div>
                      <strong className="text-ink-200">Interactive Risk Triage:</strong> Filter by High/Low Risk, sort by probability, and inspect individual metric contributions.
                    </div>
                  </div>
                  <div className="flex items-start gap-3">
                    <span className="flex h-5 w-5 items-center justify-center rounded-full bg-emerald-500/20 text-[10px] font-bold text-emerald-400 shrink-0 mt-0.5">
                      4
                    </span>
                    <div>
                      <strong className="text-ink-200">Export Scored Results:</strong> Download the enriched CSV dataset with predicted risk flags for your QA workflows.
                    </div>
                  </div>
                </div>
              </div>

              <div className="mt-6 pt-4 border-t border-ink-800/60 flex items-center justify-between">
                <Link to="/analysis">
                  <Button variant="primary" icon={ArrowRight}>
                    Launch Risk Screening
                  </Button>
                </Link>
                <span className="text-[11px] text-ink-500">PROMISE/CKJM Format</span>
              </div>
            </div>
          </div>
        </section>

        {/* Section 4: Simple Three-Step Workflow */}
        <section id="workflow" className="space-y-8 scroll-mt-20">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-iris-400">
              <CheckCircle2 className="h-4 w-4" /> Intuitive Process
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-ink-50 sm:text-3xl">
              How the Workbench Works
            </h2>
            <p className="mx-auto max-w-2xl text-xs text-ink-400 sm:text-sm">
              Three straightforward steps from data intake to actionable engineering conclusions.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-3">
            <div className="relative rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-iris-500/10 text-base font-bold text-iris-300">
                1
              </div>
              <h3 className="text-base font-bold text-ink-100">Select Your Task</h3>
              <p className="text-xs leading-relaxed text-ink-400">
                Decide whether you want to inspect source-code structure from a project repository or screen
                defect risk on a compatible tabular metric dataset.
              </p>
            </div>

            <div className="relative rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-iris-500/10 text-base font-bold text-iris-300">
                2
              </div>
              <h3 className="text-base font-bold text-ink-100">Run the Analysis</h3>
              <p className="text-xs leading-relaxed text-ink-400">
                Upload your Java/Python archive for automatic code parsing, or supply your formatted
                CSV dataset for machine learning-based risk scoring.
              </p>
            </div>

            <div className="relative rounded-2xl border border-ink-800 bg-ink-900/40 p-6 space-y-3">
              <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-iris-500/10 text-base font-bold text-iris-300">
                3
              </div>
              <h3 className="text-base font-bold text-ink-100">Review & Export Findings</h3>
              <p className="text-xs leading-relaxed text-ink-400">
                Explore complexity hotspots on the dashboard, triage risk classifications, and export
                audit deliverables in CSV, JSON, or printable PDF formats.
              </p>
            </div>
          </div>
        </section>

        {/* Section 5: Built for Responsible Analysis */}
        <section id="responsible-analysis" className="space-y-6 scroll-mt-20">
          <div className="text-center space-y-2">
            <div className="inline-flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-iris-400">
              <ShieldCheck className="h-4 w-4" /> Integrity by Design
            </div>
            <h2 className="text-2xl font-bold tracking-tight text-ink-50 sm:text-3xl">
              Built for Responsible Analysis
            </h2>
            <p className="mx-auto max-w-2xl text-xs text-ink-400 sm:text-sm">
              We design our software analytics tools with clear boundaries so that teams make decisions
              based on reliable, honest information.
            </p>
          </div>

          <div className="grid gap-6 md:grid-cols-3 text-xs leading-relaxed">
            {/* Disclaimer 1: Independent Workflows */}
            <div className="rounded-2xl border border-ink-800 bg-ink-900/40 p-5 space-y-2.5">
              <div className="flex items-center gap-2 font-bold text-ink-100">
                <Layers className="h-4 w-4 text-iris-400 shrink-0" />
                Independent Workflows
              </div>
              <p className="text-ink-400">
                Source code structure analysis and dataset risk screening operate independently. Raw source
                code metrics are not fed directly into the machine learning defect screener, keeping both
                pipelines reliable and transparent.
              </p>
            </div>

            {/* Disclaimer 2: Complexity vs Bug Proof */}
            <div className="rounded-2xl border border-ink-800 bg-ink-900/40 p-5 space-y-2.5">
              <div className="flex items-center gap-2 font-bold text-ink-100">
                <AlertTriangle className="h-4 w-4 text-warn shrink-0" />
                Complexity is an Indicator, Not Proof
              </div>
              <p className="text-ink-400">
                High cyclomatic complexity and deep inheritance highlight code that is harder to understand, test,
                and maintain. They serve as valuable refactoring guides, but do not guarantee that defects exist.
              </p>
            </div>

            {/* Disclaimer 3: Dataset Compatibility */}
            <div className="rounded-2xl border border-ink-800 bg-ink-900/40 p-5 space-y-2.5">
              <div className="flex items-center gap-2 font-bold text-ink-100">
                <HelpCircle className="h-4 w-4 text-emerald-400 shrink-0" />
                Dataset Compatibility Required
              </div>
              <p className="text-ink-400">
                The machine learning defect screener is trained on recognized benchmark datasets. It requires
                tabular CSV files matching standard object-oriented software engineering metrics to produce
                valid risk scores.
              </p>
            </div>
          </div>
        </section>

        {/* Section 6: Final CTA Card */}
        <section className="relative overflow-hidden rounded-3xl border border-iris-500/30 bg-gradient-to-r from-iris-500/10 via-ink-900 to-indigo-500/10 p-8 sm:p-12 text-center space-y-6">
          <div className="space-y-2">
            <h2 className="text-2xl font-bold tracking-tight text-ink-50 sm:text-3xl">
              Ready to Explore Your Projects?
            </h2>
            <p className="mx-auto max-w-xl text-xs text-ink-300 sm:text-sm">
              Enter the analytics workspace to inspect code complexity, screen defect risk on compatible
              datasets, or export comprehensive audit reports.
            </p>
          </div>

          <div className="flex flex-wrap items-center justify-center gap-3">
            <Link to="/dashboard">
              <Button variant="primary" icon={LayoutDashboard}>
                Launch Analytics Dashboard
              </Button>
            </Link>
            <Link to="/projects">
              <Button variant="secondary" icon={FolderArchive}>
                Upload Project Archive
              </Button>
            </Link>
            <Link to="/analysis">
              <Button variant="secondary" icon={FileSpreadsheet}>
                Explore Risk Screening
              </Button>
            </Link>
          </div>
        </section>
      </main>

      {/* Product Footer */}
      <footer className="border-t border-ink-800/80 bg-ink-950 py-12 text-xs text-ink-400">
        <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8 space-y-8">
          <div className="flex flex-col gap-6 md:flex-row md:items-center md:justify-between">
            <div className="space-y-1">
              <div className="flex items-center gap-2 font-bold text-ink-100">
                <Layers className="h-4 w-4 text-iris-400" />
                Software Intelligence Workbench
              </div>
              <p className="text-ink-500">
                Machine Learning-Based Software Project Analytics & Code Complexity Profiling
              </p>
            </div>

            <div className="flex flex-wrap items-center gap-4 text-xs">
              <Link to="/dashboard" className="hover:text-ink-200">
                Dashboard
              </Link>
              <Link to="/projects" className="hover:text-ink-200">
                Project Intake
              </Link>
              <Link to="/analysis" className="hover:text-ink-200">
                CSV Risk Analysis
              </Link>
              <Link to="/predict" className="hover:text-ink-200">
                Manual Risk Predictor
              </Link>
              <Link to="/reports" className="hover:text-ink-200">
                Reports Hub
              </Link>
            </div>
          </div>

          <div className="border-t border-ink-800/60 pt-6 flex flex-col gap-2 sm:flex-row sm:items-center sm:justify-between text-[11px] text-ink-500">
            <p>
              Designed for reliable software engineering audits and metrics-based quality screening.
            </p>
            <p>
              Source-code analysis & machine learning screening operate in distinct, dedicated workflows.
            </p>
          </div>
        </div>
      </footer>
    </div>
  )
}
