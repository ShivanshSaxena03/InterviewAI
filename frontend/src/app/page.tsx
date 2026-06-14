"use client"

import React from "react"
import Link from "next/link"
import { useSession } from "next-auth/react"

export default function LandingPage() {
  const { data: session } = useSession()

  return (
    <div className="relative min-h-screen bg-black overflow-hidden flex flex-col font-sans">
      
      {/* Visual background grid overlays */}
      <div className="absolute inset-0 bg-[linear-gradient(to_right,#1f1f1f_1px,transparent_1px),linear-gradient(to_bottom,#1f1f1f_1px,transparent_1px)] bg-[size:4rem_4rem] [mask-image:radial-gradient(ellipse_60%_50%_at_50%_0%,#000_70%,transparent_100%)] opacity-35" />

      {/* HEADER NAVBAR */}
      <header className="relative z-10 w-full px-6 py-5 border-b border-neutral-900 bg-black/55 backdrop-blur-md">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-indigo-500 via-sky-500 to-emerald-500">
              InterviewAI
            </span>
          </div>
          
          <nav className="hidden md:flex items-center space-x-8 text-sm font-medium text-neutral-400">
            <a href="#features" className="hover:text-white transition-colors">Features</a>
            <a href="#pricing" className="hover:text-white transition-colors">Pricing</a>
            <a href="#testimonials" className="hover:text-white transition-colors">Enterprise</a>
          </nav>

          <div className="flex items-center space-x-4">
            {session ? (
              <Link
                href="/dashboard"
                className="px-4 py-2 text-sm font-semibold rounded-lg bg-indigo-600 text-white hover:bg-indigo-500 transition-colors shadow-lg"
              >
                Go to Dashboard
              </Link>
            ) : (
              <>
                <Link href="/auth/signin" className="text-sm font-medium text-neutral-300 hover:text-white transition-colors">
                  Log in
                </Link>
                <Link
                  href="/auth/signin"
                  className="px-4 py-2 text-sm font-semibold rounded-lg bg-indigo-600 text-white hover:bg-indigo-500 transition-colors shadow-lg"
                >
                  Start Free Trial
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      {/* HERO SECTION */}
      <section className="relative z-10 flex-1 flex flex-col items-center justify-center text-center px-6 py-20 max-w-5xl mx-auto space-y-8">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full border border-indigo-500/25 bg-indigo-500/10 text-indigo-400 text-xs font-semibold tracking-wide uppercase">
          ✨ Next-Generation Interview Assessment
        </div>
        
        <h1 className="text-5xl md:text-7xl font-extrabold tracking-tight text-white leading-tight">
          Automate Candidate Evaluations <br/>
          <span className="bg-clip-text text-transparent bg-gradient-to-r from-indigo-500 via-sky-400 to-emerald-400">
            Using Real-time AI Intelligence
          </span>
        </h1>
        
        <p className="text-lg md:text-xl text-neutral-400 max-w-3xl leading-relaxed">
          InterviewAI joins your Google Meet rooms, handles speaker diarization automatically, evaluates technical skills across nine distinct vectors, flags cheating behaviors, and generates downloadable reports.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-4 w-full max-w-md">
          <Link
            href="/auth/signin"
            className="w-full sm:w-auto px-8 py-3.5 text-base font-semibold rounded-xl bg-indigo-600 text-white hover:bg-indigo-500 transition-all shadow-xl hover:shadow-indigo-500/10 hover:scale-[1.01]"
          >
            Get Started Free
          </Link>
          <a
            href="#features"
            className="w-full sm:w-auto px-8 py-3.5 text-base font-semibold rounded-xl border border-neutral-800 bg-neutral-950 text-neutral-300 hover:text-white hover:bg-neutral-900 transition-all"
          >
            Explore Features
          </a>
        </div>
      </section>

      {/* FEATURES SECTION */}
      <section id="features" className="relative z-10 py-24 border-t border-neutral-900 bg-black/40">
        <div className="max-w-7xl mx-auto px-6 space-y-16">
          <div className="text-center space-y-4 max-w-3xl mx-auto">
            <h2 className="text-3xl md:text-4xl font-bold text-white">Advanced Meeting Intelligence</h2>
            <p className="text-neutral-400">
              Designed for high-growth recruiters and tech teams. Scale candidate sourcing and filtering without manual friction.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            <div className="p-8 rounded-2xl border border-neutral-900 bg-neutral-950/60 space-y-4">
              <div className="h-10 w-10 rounded-lg bg-indigo-500/10 border border-indigo-500/20 flex items-center justify-center text-indigo-400">
                🤖
              </div>
              <h3 className="text-lg font-bold text-white">Automated Meeting Bot</h3>
              <p className="text-sm text-neutral-400">
                Pipes meeting audio from Google Meet directly into our async transcription stream. Joins automatically at scheduled times.
              </p>
            </div>
            
            <div className="p-8 rounded-2xl border border-neutral-900 bg-neutral-950/60 space-y-4">
              <div className="h-10 w-10 rounded-lg bg-sky-500/10 border border-sky-500/20 flex items-center justify-center text-sky-400">
                🔊
              </div>
              <h3 className="text-lg font-bold text-white">Speaker Identification</h3>
              <p className="text-sm text-neutral-400">
                Classifies interviewer vs candidate using introductions, speech statistics, resume comparison and audio patterns.
              </p>
            </div>

            <div className="p-8 rounded-2xl border border-neutral-900 bg-neutral-950/60 space-y-4">
              <div className="h-10 w-10 rounded-lg bg-emerald-500/10 border border-emerald-500/20 flex items-center justify-center text-emerald-400">
                📊
              </div>
              <h3 className="text-lg font-bold text-white">Real-Time Evaluation</h3>
              <p className="text-sm text-neutral-400">
                Answers are evaluated instantly on depth of knowledge, communication, accuracy, and logic. Renders live scores.
              </p>
            </div>
          </div>
        </div>
      </section>

      {/* PRICING SECTION */}
      <section id="pricing" className="relative z-10 py-24 border-t border-neutral-900">
        <div className="max-w-7xl mx-auto px-6 space-y-16">
          <div className="text-center space-y-4 max-w-3xl mx-auto">
            <h2 className="text-3xl md:text-4xl font-bold text-white">Flexible Plans for Every Team</h2>
            <p className="text-neutral-400">
              Start free and upgrade as your hiring pipeline grows.
            </p>
          </div>

          <div className="grid md:grid-cols-3 gap-8">
            {/* Free Plan */}
            <div className="p-8 rounded-2xl border border-neutral-900 bg-neutral-950 flex flex-col justify-between space-y-6">
              <div className="space-y-4">
                <h3 className="text-lg font-semibold text-neutral-400">Free</h3>
                <div className="flex items-baseline">
                  <span className="text-4xl font-extrabold text-white">$0</span>
                  <span className="ml-1 text-sm text-neutral-500">/ month</span>
                </div>
                <p className="text-sm text-neutral-400">Perfect for initial trials and evaluation testing.</p>
                <ul className="space-y-2.5 text-sm text-neutral-400">
                  <li className="flex items-center gap-2">✓ 3 Interviews per month</li>
                  <li className="flex items-center gap-2">✓ Live transcript</li>
                  <li className="flex items-center gap-2">✓ Basic AI scoring</li>
                  <li className="flex items-center gap-2">✓ PDF report downloads</li>
                </ul>
              </div>
              <Link href="/auth/signin" className="w-full text-center py-2.5 rounded-lg border border-neutral-800 text-white font-medium hover:bg-neutral-900 transition-colors">
                Start Free
              </Link>
            </div>

            {/* Pro Plan */}
            <div className="p-8 rounded-2xl border border-indigo-500 bg-neutral-950 flex flex-col justify-between space-y-6 relative">
              <div className="absolute top-0 right-6 -translate-y-1/2 px-3 py-0.5 rounded-full bg-indigo-600 text-white text-xs font-semibold tracking-wide uppercase">
                Most Popular
              </div>
              <div className="space-y-4">
                <h3 className="text-lg font-semibold text-indigo-400">Pro</h3>
                <div className="flex items-baseline">
                  <span className="text-4xl font-extrabold text-white">$149</span>
                  <span className="ml-1 text-sm text-neutral-500">/ month</span>
                </div>
                <p className="text-sm text-neutral-400">For active recruiters and tech lead managers.</p>
                <ul className="space-y-2.5 text-sm text-neutral-400">
                  <li className="flex items-center gap-2">✓ 50 Interviews per month</li>
                  <li className="flex items-center gap-2">✓ Advanced Speaker ID</li>
                  <li className="flex items-center gap-2">✓ Cheating/Assistance detection</li>
                  <li className="flex items-center gap-2">✓ Detailed resume alignment</li>
                  <li className="flex items-center gap-2">✓ Team collaboration sharing</li>
                </ul>
              </div>
              <Link href="/auth/signin" className="w-full text-center py-2.5 rounded-lg bg-indigo-600 text-white font-medium hover:bg-indigo-500 transition-colors shadow-lg">
                Upgrade to Pro
              </Link>
            </div>

            {/* Enterprise Plan */}
            <div className="p-8 rounded-2xl border border-neutral-900 bg-neutral-950 flex flex-col justify-between space-y-6">
              <div className="space-y-4">
                <h3 className="text-lg font-semibold text-neutral-400">Enterprise</h3>
                <div className="flex items-baseline">
                  <span className="text-4xl font-extrabold text-white">Custom</span>
                </div>
                <p className="text-sm text-neutral-400">For enterprise teams requiring strict SLAs and custom integrations.</p>
                <ul className="space-y-2.5 text-sm text-neutral-400">
                  <li className="flex items-center gap-2">✓ Unlimited interviews</li>
                  <li className="flex items-center gap-2">✓ Dedicated cluster processing</li>
                  <li className="flex items-center gap-2">✓ API access for direct custom bots</li>
                  <li className="flex items-center gap-2">✓ Custom role-specific models</li>
                  <li className="flex items-center gap-2">✓ SSO and audit logging compliance</li>
                </ul>
              </div>
              <Link href="/auth/signin" className="w-full text-center py-2.5 rounded-lg border border-neutral-800 text-white font-medium hover:bg-neutral-900 transition-colors">
                Contact Sales
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* FOOTER */}
      <footer className="relative z-10 w-full py-10 border-t border-neutral-900 bg-black text-center text-sm text-neutral-600">
        <div className="max-w-7xl mx-auto px-6 flex flex-col md:flex-row items-center justify-between gap-4">
          <p>© {new Date().getFullYear()} InterviewAI Inc. All rights reserved.</p>
          <div className="flex space-x-6 text-neutral-400">
            <a href="#" className="hover:text-white transition-colors">Privacy</a>
            <a href="#" className="hover:text-white transition-colors">Terms</a>
            <a href="#" className="hover:text-white transition-colors">Support</a>
          </div>
        </div>
      </footer>
    </div>
  )
}
