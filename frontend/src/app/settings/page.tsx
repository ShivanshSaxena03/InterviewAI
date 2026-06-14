"use client"

import React, { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useSession } from "next-auth/react"
import { api } from "@/services/api"

export default function SettingsPage() {
  const { data: session, status: authStatus } = useSession()
  const router = useRouter()

  const [orgData, setOrgData] = useState<any>(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")

  // Invite form state
  const [inviteEmail, setInviteEmail] = useState("")
  const [inviteName, setInviteName] = useState("")
  const [inviteLoading, setInviteLoading] = useState(false)
  const [inviteMessage, setInviteMessage] = useState("")

  const fetchOrgData = async () => {
    try {
      setLoading(true)
      const data = await api.get("/organizations/me")
      setOrgData(data)
    } catch (err: any) {
      console.warn("Using mock organization fallback data", err)
      setupMockOrg()
    } finally {
      setLoading(false)
    }
  }

  const setupMockOrg = () => {
    setOrgData({
      id: "demo-org-id",
      name: "InterviewAI Demo Inc.",
      logoUrl: null,
      stripeId: "sub_mock123",
      subscription: {
        planType: "PRO",
        status: "ACTIVE",
        interviewsCount: 12,
        teamLimit: 20
      },
      members: [
        { id: "u1", name: "Rahul Saxena", email: "rahul@interviewai.com", role: "ORGANIZATION_ADMIN" },
        { id: "u2", name: "Sarah Connor", email: "sarah@interviewai.com", role: "RECRUITER" }
      ]
    })
  }

  useEffect(() => {
    if (authStatus === "unauthenticated") {
      router.push("/auth/signin")
    } else if (authStatus === "authenticated") {
      fetchOrgData()
    }
  }, [authStatus])

  // Handle Logo upload
  const handleLogoUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    try {
      const formData = new FormData()
      formData.append("logo", file)
      const res = await api.postMultipart("/organizations/logo", formData)
      
      setOrgData((prev: any) => ({
        ...prev,
        logoUrl: res.logoUrl
      }))
    } catch (err) {
      console.error("Failed to upload logo", err)
    }
  }

  // Handle Team member invite
  const handleInviteSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!inviteEmail) return

    setInviteLoading(true)
    setInviteMessage("")
    try {
      await api.post("/organizations/invite", {
        email: inviteEmail,
        name: inviteName
      })
      setInviteMessage("Invitation sent successfully!")
      setInviteEmail("")
      setInviteName("")
      
      // Refresh roster list
      fetchOrgData()
    } catch (err: any) {
      setInviteMessage(err.message || "Failed to invite user")
    } finally {
      setInviteLoading(false)
    }
  }

  if (authStatus === "loading" || loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-foreground">
        <div className="space-y-4 text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent mx-auto" />
          <p className="text-sm text-muted-foreground">Loading workspace preferences...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background text-foreground font-sans pb-20">
      
      {/* NAVBAR */}
      <header className="border-b border-border bg-card/40 backdrop-blur-md px-6 py-4 flex items-center justify-between sticky top-0 z-40">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => router.push("/dashboard")}
            className="text-xs font-semibold text-muted-foreground hover:text-foreground border border-border px-2 py-1 rounded"
          >
            ← Back to Dashboard
          </button>
          <span className="text-sm font-bold">Workspace Configuration</span>
        </div>
      </header>

      {/* SETTINGS CONTENT WRAPPER */}
      <main className="max-w-4xl mx-auto px-6 py-10 space-y-10">
        
        <div>
          <h1 className="text-3xl font-bold tracking-tight">Organization Profile</h1>
          <p className="text-sm text-muted-foreground">Configure branding, review subscription tiers, and invite recruiters.</p>
        </div>

        {/* SECTION 1: BRANDING */}
        <section className="p-6 border border-border bg-card rounded-xl space-y-6">
          <h2 className="text-lg font-bold">Workspace Branding</h2>
          
          <div className="flex items-center gap-6">
            <div className="h-16 w-16 rounded-xl bg-neutral-900 border border-border flex items-center justify-center overflow-hidden">
              {orgData.logoUrl ? (
                <img src={orgData.logoUrl} alt="Organization Logo" className="h-full w-full object-cover" />
              ) : (
                <span className="text-xl">🏢</span>
              )}
            </div>

            <div className="space-y-2">
              <p className="text-sm font-semibold">{orgData.name}</p>
              <label className="inline-block px-3 py-1.5 text-xs font-semibold rounded bg-indigo-600 hover:bg-indigo-500 text-white transition-colors cursor-pointer">
                Upload New Logo
                <input
                  type="file"
                  accept="image/*"
                  onChange={handleLogoUpload}
                  className="hidden"
                />
              </label>
            </div>
          </div>
        </section>

        {/* SECTION 2: BILLING & SUBSCRIPTIONS */}
        <section className="p-6 border border-border bg-card rounded-xl space-y-6">
          <div className="flex justify-between items-center border-b border-border pb-4">
            <h2 className="text-lg font-bold">Subscription & Billing</h2>
            <span className="px-2.5 py-0.5 rounded-full text-xs font-bold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
              {orgData.subscription.planType} Plan
            </span>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-6">
            <div className="space-y-1">
              <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Interviews Conducted</p>
              <p className="text-xl font-extrabold">{orgData.subscription.interviewsCount} / 50 Credits</p>
              <p className="text-[10px] text-muted-foreground">Plan resets monthly.</p>
            </div>
            
            <div className="space-y-1">
              <p className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Billing Status</p>
              <p className="text-xl font-extrabold text-emerald-400">{orgData.subscription.status}</p>
              <p className="text-[10px] text-muted-foreground">Next billing date is next month.</p>
            </div>
          </div>
        </section>

        {/* SECTION 3: TEAM MEMBERS */}
        <section className="p-6 border border-border bg-card rounded-xl space-y-6">
          <h2 className="text-lg font-bold">Recruiter Team Members</h2>
          
          <div className="divide-y divide-border">
            {orgData.members.map((member: any) => (
              <div key={member.id} className="py-3 flex justify-between items-center text-sm">
                <div>
                  <div className="font-semibold">{member.name}</div>
                  <div className="text-xs text-muted-foreground">{member.email}</div>
                </div>
                <span className="text-xs px-2 py-0.5 rounded border border-border bg-muted/35 text-muted-foreground">
                  {member.role.replace("_", " ")}
                </span>
              </div>
            ))}
          </div>

          {/* Invite form */}
          <div className="border-t border-border pt-6 space-y-4">
            <h3 className="text-sm font-bold text-foreground">Invite Recruiter</h3>
            
            {inviteMessage && (
              <div className="p-3 text-xs rounded bg-indigo-500/10 text-indigo-400 border border-indigo-500/20">
                {inviteMessage}
              </div>
            )}

            <form onSubmit={handleInviteSubmit} className="grid grid-cols-1 sm:grid-cols-3 gap-4">
              <input
                type="text"
                placeholder="Rahul Saxena"
                value={inviteName}
                onChange={(e) => setInviteName(e.target.value)}
                className="rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <input
                type="email"
                required
                placeholder="recruiter@interviewai.com"
                value={inviteEmail}
                onChange={(e) => setInviteEmail(e.target.value)}
                className="rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary"
              />
              <button
                type="submit"
                disabled={inviteLoading}
                className="rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white font-semibold py-2 text-sm cursor-pointer disabled:opacity-50"
              >
                {inviteLoading ? "Sending..." : "Send Invite"}
              </button>
            </form>
          </div>
        </section>

      </main>
    </div>
  )
}
