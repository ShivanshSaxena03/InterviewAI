"use client"

import React, { useState, useEffect } from "react"
import { useRouter } from "next/navigation"
import { useSession, signOut } from "next-auth/react"
import { api } from "@/services/api"
import { Interview } from "@/types"

export default function DashboardPage() {
  const { data: session, status: authStatus } = useSession()
  const router = useRouter()

  const [interviews, setInterviews] = useState<Interview[]>([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  
  // Search & Filter state
  const [searchTerm, setSearchTerm] = useState("")
  const [statusFilter, setStatusFilter] = useState("ALL")
  const [roleFilter, setRoleFilter] = useState("ALL")

  // Modal form state
  const [showModal, setShowModal] = useState(false)
  const [candidateName, setCandidateName] = useState("")
  const [candidateEmail, setCandidateEmail] = useState("")
  const [candidatePhone, setCandidatePhone] = useState("")
  const [roleApplied, setRoleApplied] = useState("Frontend Developer")
  const [requiredSkills, setRequiredSkills] = useState("")
  const [meetLink, setMeetLink] = useState("")
  const [scheduledAt, setScheduledAt] = useState("")
  const [resumeFile, setResumeFile] = useState<File | null>(null)
  const [modalLoading, setModalLoading] = useState(false)
  const [modalError, setModalError] = useState("")

  // Fetch interviews list
  const fetchInterviews = async () => {
    try {
      setLoading(true)
      const data = await api.get("/interviews")
      setInterviews(data)
    } catch (err: any) {
      setError(err.message || "Failed to load interviews")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    if (authStatus === "unauthenticated") {
      router.push("/auth/signin")
    } else if (authStatus === "authenticated") {
      fetchInterviews()
    }
  }, [authStatus])

  // Handle Form Submission
  const handleScheduleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!candidateName || !candidateEmail || !meetLink || !scheduledAt || !resumeFile) {
      setModalError("Please fill in all required fields and upload a resume.")
      return
    }

    setModalLoading(true)
    setModalError("")

    try {
      const formData = new FormData()
      formData.append("candidateName", candidateName)
      formData.append("candidateEmail", candidateEmail)
      if (candidatePhone) formData.append("candidatePhone", candidatePhone)
      formData.append("roleApplied", roleApplied)
      formData.append("requiredSkills", requiredSkills || "React, JavaScript")
      formData.append("meetLink", meetLink)
      formData.append("scheduledAt", new Date(scheduledAt).toISOString())
      formData.append("resume", resumeFile)

      await api.postMultipart("/interviews", formData)
      
      // Close modal & reset fields
      setShowModal(false)
      setCandidateName("")
      setCandidateEmail("")
      setCandidatePhone("")
      setRequiredSkills("")
      setMeetLink("")
      setScheduledAt("")
      setResumeFile(null)
      
      // Refresh list
      fetchInterviews()
    } catch (err: any) {
      setModalError(err.message || "Failed to schedule interview")
    } finally {
      setModalLoading(false)
    }
  }

  // Filter logic
  const filteredInterviews = interviews.filter((item) => {
    const candidate = item.candidate
    const matchesSearch =
      candidate?.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
      candidate?.email.toLowerCase().includes(searchTerm.toLowerCase()) ||
      item.roleApplied.toLowerCase().includes(searchTerm.toLowerCase())
      
    const matchesStatus = statusFilter === "ALL" || item.status === statusFilter
    const matchesRole = roleFilter === "ALL" || item.roleApplied === roleFilter
    
    return matchesSearch && matchesStatus && matchesRole
  })

  // Get unique roles for filter dropdown
  const uniqueRoles = Array.from(new Set(interviews.map((i) => i.roleApplied)))

  if (authStatus === "loading" || loading) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background text-foreground">
        <div className="space-y-4 text-center">
          <div className="h-8 w-8 animate-spin rounded-full border-4 border-indigo-600 border-t-transparent mx-auto" />
          <p className="text-sm text-muted-foreground">Syncing dashboard data...</p>
        </div>
      </div>
    )
  }

  return (
    <div className="min-h-screen bg-background text-foreground font-sans">
      
      {/* NAVBAR */}
      <header className="border-b border-border bg-card/40 backdrop-blur-md sticky top-0 z-40 px-6 py-4">
        <div className="max-w-7xl mx-auto flex items-center justify-between">
          <div className="flex items-center space-x-2">
            <span className="text-lg font-bold bg-clip-text text-transparent bg-gradient-to-r from-indigo-500 to-sky-400">
              InterviewAI
            </span>
            <span className="text-xs px-2 py-0.5 rounded bg-muted text-muted-foreground border border-border">
              Recruiter Dashboard
            </span>
          </div>

          <div className="flex items-center space-x-6">
            <span className="text-sm font-medium text-muted-foreground hidden sm:inline">
              Welcome, {session?.user?.name || session?.user?.email}
            </span>
            <button
              onClick={() => router.push("/settings")}
              className="text-sm font-medium text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
            >
              Settings
            </button>
            <button
              onClick={() => signOut({ callbackUrl: "/" })}
              className="text-sm font-semibold text-destructive hover:text-opacity-80 transition-colors cursor-pointer"
            >
              Sign Out
            </button>
          </div>
        </div>
      </header>

      {/* DASHBOARD CONTAINER */}
      <main className="max-w-7xl mx-auto px-6 py-10 space-y-10">
        
        {/* UPPER HEADER */}
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold tracking-tight">Interviews Workspace</h1>
            <p className="text-sm text-muted-foreground">Manage ongoing candidate assessments and review reports.</p>
          </div>
          
          <button
            onClick={() => setShowModal(true)}
            className="inline-flex items-center justify-center px-4 py-2.5 text-sm font-semibold rounded-lg bg-indigo-600 text-white hover:bg-indigo-500 transition-colors shadow-lg cursor-pointer"
          >
            + Schedule Interview
          </button>
        </div>

        {/* METRICS CARDS */}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
          <div className="p-6 border border-border bg-card rounded-xl shadow-sm space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Total Bookings</p>
            <p className="text-3xl font-extrabold">{interviews.length}</p>
          </div>
          <div className="p-6 border border-border bg-card rounded-xl shadow-sm space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Active Streams</p>
            <p className="text-3xl font-extrabold text-indigo-400">
              {interviews.filter((i) => ["RECORDING", "WAITING", "JOINING"].includes(i.status)).length}
            </p>
          </div>
          <div className="p-6 border border-border bg-card rounded-xl shadow-sm space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-muted-foreground">Average Candidate Rating</p>
            <p className="text-3xl font-extrabold text-emerald-400">
              {interviews.filter((i) => i.status === "COMPLETED").length > 0
                ? `${(
                    interviews
                      .filter((i) => i.status === "COMPLETED")
                      .reduce((acc, curr) => acc + curr.overallScore, 0) /
                    interviews.filter((i) => i.status === "COMPLETED").length
                  ).toFixed(1)} / 10`
                : "N/A"}
            </p>
          </div>
        </div>

        {/* SEARCH & FILTERS BAR */}
        <div className="flex flex-col sm:flex-row gap-4 items-center justify-between border-b border-border pb-6">
          <input
            type="text"
            placeholder="Search candidates, roles..."
            value={searchTerm}
            onChange={(e) => setSearchTerm(e.target.value)}
            className="w-full sm:max-w-md rounded-lg border border-border bg-card/60 px-4 py-2 text-sm placeholder:text-muted-foreground focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
          />

          <div className="flex gap-4 w-full sm:w-auto">
            <select
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="rounded-lg border border-border bg-card/60 px-3 py-2 text-sm focus:outline-none text-muted-foreground"
            >
              <option value="ALL">All Statuses</option>
              <option value="SCHEDULED">Scheduled</option>
              <option value="RECORDING">Live Recording</option>
              <option value="COMPLETED">Completed</option>
              <option value="FAILED">Failed</option>
            </select>

            <select
              value={roleFilter}
              onChange={(e) => setRoleFilter(e.target.value)}
              className="rounded-lg border border-border bg-card/60 px-3 py-2 text-sm focus:outline-none text-muted-foreground"
            >
              <option value="ALL">All Roles</option>
              {uniqueRoles.map((role) => (
                <option key={role} value={role}>{role}</option>
              ))}
            </select>
          </div>
        </div>

        {/* INTERVIEWS LISTINGS TABLE */}
        {filteredInterviews.length === 0 ? (
          <div className="text-center py-20 border border-dashed border-border rounded-xl space-y-4">
            <p className="text-sm text-muted-foreground">No interviews found matching the filters.</p>
            <button
              onClick={() => setShowModal(true)}
              className="text-xs font-semibold text-indigo-400 hover:text-indigo-300"
            >
              Schedule a new one now.
            </button>
          </div>
        ) : (
          <div className="overflow-x-auto border border-border bg-card rounded-xl">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-border bg-muted/20 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                  <th className="px-6 py-4">Candidate</th>
                  <th className="px-6 py-4">Role Applied</th>
                  <th className="px-6 py-4">Scheduled Date</th>
                  <th className="px-6 py-4">Status</th>
                  <th className="px-6 py-4">Score</th>
                  <th className="px-6 py-4 text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border text-sm">
                {filteredInterviews.map((item) => (
                  <tr key={item.id} className="hover:bg-muted/10 transition-colors">
                    <td className="px-6 py-4">
                      <div>
                        <div className="font-semibold text-foreground">{item.candidate?.name}</div>
                        <div className="text-xs text-muted-foreground">{item.candidate?.email}</div>
                      </div>
                    </td>
                    <td className="px-6 py-4 font-medium">{item.roleApplied}</td>
                    <td className="px-6 py-4 text-muted-foreground">
                      {new Date(item.scheduledAt).toLocaleString([], {
                        dateStyle: "medium",
                        timeStyle: "short",
                      })}
                    </td>
                    <td className="px-6 py-4">
                      <span className={`inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold border ${
                        item.status === "COMPLETED"
                          ? "bg-emerald-500/10 text-emerald-400 border-emerald-500/20"
                          : item.status === "RECORDING"
                          ? "bg-indigo-500/10 text-indigo-400 border-indigo-500/20 animate-pulse"
                          : item.status === "FAILED"
                          ? "bg-red-500/10 text-red-400 border-red-500/20"
                          : "bg-amber-500/10 text-amber-400 border-amber-500/20"
                      }`}>
                        {item.status}
                      </span>
                    </td>
                    <td className="px-6 py-4 font-bold">
                      {item.status === "COMPLETED" ? `${item.overallScore} / 10` : "-"}
                    </td>
                    <td className="px-6 py-4 text-right">
                      {["RECORDING", "WAITING", "JOINING"].includes(item.status) ? (
                        <button
                          onClick={() => router.push(`/interviews/${item.id}/live`)}
                          className="px-3 py-1 text-xs font-semibold bg-indigo-600 hover:bg-indigo-500 text-white rounded cursor-pointer"
                        >
                          Join Live Monitor
                        </button>
                      ) : item.status === "COMPLETED" ? (
                        <button
                          onClick={() => router.push(`/interviews/${item.id}/report`)}
                          className="px-3 py-1 text-xs font-semibold bg-neutral-800 hover:bg-neutral-700 border border-border text-foreground rounded cursor-pointer"
                        >
                          View Report
                        </button>
                      ) : (
                        <a
                          href={item.meetLink}
                          target="_blank"
                          rel="noreferrer"
                          className="text-xs font-semibold text-indigo-400 hover:text-indigo-300"
                        >
                          Google Meet
                        </a>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </main>

      {/* SCHEDULE INTERVIEW MODAL */}
      {showModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/75 backdrop-blur-sm overflow-y-auto">
          <div className="w-full max-w-2xl bg-card border border-border rounded-xl shadow-2xl p-6 my-8 space-y-6">
            <div className="flex items-center justify-between border-b border-border pb-4">
              <h2 className="text-xl font-bold">Schedule New Assessment</h2>
              <button
                onClick={() => setShowModal(false)}
                className="text-muted-foreground hover:text-foreground text-lg cursor-pointer"
              >
                ✕
              </button>
            </div>

            {modalError && (
              <div className="p-3 text-sm rounded-lg bg-destructive/15 text-destructive border border-destructive/20">
                {modalError}
              </div>
            )}

            <form onSubmit={handleScheduleSubmit} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Candidate Name *
                </label>
                <input
                  type="text"
                  required
                  placeholder="John Doe"
                  value={candidateName}
                  onChange={(e) => setCandidateName(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Candidate Email *
                </label>
                <input
                  type="email"
                  required
                  placeholder="john.doe@gmail.com"
                  value={candidateEmail}
                  onChange={(e) => setCandidateEmail(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Phone (Optional)
                </label>
                <input
                  type="text"
                  placeholder="+1 (555) 019-2834"
                  value={candidatePhone}
                  onChange={(e) => setCandidatePhone(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Role Applied For *
                </label>
                <select
                  value={roleApplied}
                  onChange={(e) => setRoleApplied(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2.5 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary text-muted-foreground"
                >
                  <option value="Frontend Developer">Frontend Developer</option>
                  <option value="Backend Developer">Backend Developer</option>
                  <option value="Full Stack Developer">Full Stack Developer</option>
                  <option value="AI Engineer">AI Engineer</option>
                  <option value="Data Scientist">Data Scientist</option>
                  <option value="DevOps Engineer">DevOps Engineer</option>
                  <option value="Product Manager">Product Manager</option>
                </select>
              </div>

              <div className="space-y-1 sm:col-span-2">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Required Skills (Comma-separated) *
                </label>
                <input
                  type="text"
                  required
                  placeholder="React, TypeScript, Next.js, Redux"
                  value={requiredSkills}
                  onChange={(e) => setRequiredSkills(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Google Meet Link *
                </label>
                <input
                  type="url"
                  required
                  placeholder="https://meet.google.com/abc-defg-hij"
                  value={meetLink}
                  onChange={(e) => setMeetLink(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary"
                />
              </div>

              <div className="space-y-1">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Interview Time *
                </label>
                <input
                  type="datetime-local"
                  required
                  value={scheduledAt}
                  onChange={(e) => setScheduledAt(e.target.value)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none focus:ring-1 focus:ring-primary focus:border-primary text-muted-foreground"
                />
              </div>

              <div className="space-y-1 sm:col-span-2">
                <label className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
                  Upload PDF Resume *
                </label>
                <input
                  type="file"
                  required
                  accept=".pdf"
                  onChange={(e) => setResumeFile(e.target.files?.[0] || null)}
                  className="w-full rounded-lg border border-border bg-background px-3 py-2 text-sm focus:outline-none text-muted-foreground file:mr-4 file:py-1 file:px-3 file:rounded-md file:border-0 file:text-xs file:font-semibold file:bg-indigo-600 file:text-white hover:file:bg-indigo-500 cursor-pointer"
                />
              </div>

              <div className="sm:col-span-2 pt-4 flex gap-4 justify-end">
                <button
                  type="button"
                  onClick={() => setShowModal(false)}
                  className="px-4 py-2 text-sm font-semibold rounded-lg border border-border bg-neutral-900 text-muted-foreground hover:text-foreground cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={modalLoading}
                  className="px-6 py-2 text-sm font-semibold rounded-lg bg-indigo-600 hover:bg-indigo-500 text-white disabled:opacity-50 cursor-pointer"
                >
                  {modalLoading ? "Scheduling..." : "Create & Trigger Bot"}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}
