"use client"

import React, { useEffect, useState, useRef } from "react"
import { useParams, useRouter } from "next/navigation"
import { useSession } from "next-auth/react"
import { useStore } from "@/hooks/useStore"
import { formatTime } from "@/lib/utils"
import { api } from "@/services/api"

export default function LiveInterviewPage() {
  const { id } = useParams() as { id: string }
  const router = useRouter()
  const { data: session, status: authStatus } = useSession()

  const store = useStore()
  const [overrideCandTag, setOverrideCandTag] = useState("SPEAKER_00")
  const [overrideIntTag, setOverrideIntTag] = useState("SPEAKER_01")
  const [showOverridePanel, setShowOverridePanel] = useState(false)
  const [submittingOverride, setSubmittingOverride] = useState(false)
  
  const transcriptEndRef = useRef<HTMLDivElement>(null)

  // WebSocket Connection
  useEffect(() => {
    if (authStatus === "unauthenticated") {
      router.push("/auth/signin")
      return
    }
    
    if (authStatus !== "authenticated") return

    // Fetch current interview status first to initialize store
    const initData = async () => {
      try {
        const data = await api.get(`/interviews/${id}`)
        store.initializeInterview({
          status: data.status,
          timeElapsedSeconds: data.timeElapsedSeconds,
          candidateConfidence: data.candidateConfidence,
          interviewerConfidence: data.interviewerConfidence,
          overallScore: data.overallScore
        })
      } catch (err) {
        console.error("Failed to load initial interview metadata", err)
      }
    }
    initData()

    // Establish WebSocket Connection
    const wsUrl = `${process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8000/api/v1"}/interviews/${id}/live-ws`
    const ws = new WebSocket(wsUrl)
    
    ws.onopen = () => {
      console.log("Connected to live dashboard WebSocket")
      store.setWsConnection(ws)
    }

    ws.onmessage = (event) => {
      const data = JSON.parse(event.data)
      
      if (data.event === "update") {
        store.updateMetadata({
          timeElapsedSeconds: data.timeElapsedSeconds,
          candidateConfidence: data.candidateConfidence,
          interviewerConfidence: data.interviewerConfidence,
          overallScore: data.overallScore
        })
        
        if (data.segment) {
          store.addTranscriptSegment({
            id: Math.random().toString(),
            interviewId: id,
            startTime: data.segment.startTime,
            endTime: data.segment.endTime,
            speakerTag: data.segment.speakerRole === "CANDIDATE" ? "SPEAKER_00" : "SPEAKER_01",
            speakerRole: data.segment.speakerRole,
            text: data.segment.text,
            createdAt: new Date().toISOString()
          })
        }
        
        if (data.questions) {
          store.setQuestions(data.questions)
        }
        
        if (data.cheatingFlags) {
          // Add cheating flags
          data.cheatingFlags.forEach((f: any) => {
            store.addCheatingFlag({
              id: Math.random().toString(),
              interviewId: id,
              type: f.type,
              description: f.description,
              timestamp: f.timestamp,
              confidence: 80,
              createdAt: new Date().toISOString()
            })
          })
        }
      } else if (data.event === "status_changed") {
        store.updateMetadata({ status: data.status })
        
        if (data.status === "COMPLETED") {
          // Redirect to report page after processing completes
          router.push(`/interviews/${id}/report`)
        }
      } else if (data.event === "override_completed") {
        store.updateMetadata({
          candidateConfidence: data.candidateConfidence,
          interviewerConfidence: data.interviewerConfidence
        })
      }
    }

    ws.onclose = () => {
      console.log("WebSocket Disconnected")
      store.setWsConnection(null)
    }

    return () => {
      ws.close()
      store.resetStore()
    }
  }, [id, authStatus])

  // Scroll to bottom of transcript as new entries arrive
  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: "smooth" })
  }, [store.transcripts])

  // Timer increments locally when recording is active
  useEffect(() => {
    if (store.status !== "RECORDING") return

    const interval = setInterval(() => {
      store.updateMetadata({ timeElapsedSeconds: store.timeElapsedSeconds + 1 })
    }, 1000)

    return () => clearInterval(interval)
  }, [store.status, store.timeElapsedSeconds])

  // Submit Speaker Override
  const handleOverrideSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setSubmittingOverride(true)
    try {
      await api.post(`/interviews/${id}/override`, {
        candidate_tag: overrideCandTag,
        interviewer_tag: overrideIntTag
      })
      setShowOverridePanel(false)
    } catch (err) {
      console.error("Override failed", err)
    } finally {
      setSubmittingOverride(false)
    }
  }

  // Get active question being processed
  const currentQuestion = store.questions[store.questions.length - 1]

  return (
    <div className="flex flex-col min-h-screen bg-black text-foreground font-sans">
      
      {/* HEADER SECTION */}
      <header className="border-b border-border bg-card/60 backdrop-blur-md px-6 py-4 flex flex-col sm:flex-row items-center justify-between gap-4 sticky top-0 z-40">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => router.push("/dashboard")}
            className="text-xs font-semibold text-muted-foreground hover:text-foreground border border-border px-2 py-1 rounded"
          >
            ← Leave
          </button>
          <div>
            <h1 className="text-lg font-bold">Live Assessment Feed</h1>
            <p className="text-xs text-muted-foreground">Streaming Google Meet audio session...</p>
          </div>
        </div>

        {/* METRICS ROW */}
        <div className="flex items-center gap-6">
          <div className="text-center">
            <p className="text-[10px] uppercase font-bold text-muted-foreground">Elapsed Clock</p>
            <p className="text-lg font-bold text-indigo-400 font-mono">{formatTime(store.timeElapsedSeconds)}</p>
          </div>

          <div className="text-center">
            <p className="text-[10px] uppercase font-bold text-muted-foreground">Current Status</p>
            <span className="inline-flex items-center px-2 py-0.5 rounded text-xs font-semibold bg-indigo-500/10 text-indigo-400 border border-indigo-500/20 animate-pulse">
              {store.status}
            </span>
          </div>

          <div className="text-center">
            <p className="text-[10px] uppercase font-bold text-muted-foreground">Overall Score</p>
            <p className="text-lg font-extrabold text-emerald-400">{store.overallScore.toFixed(1)}</p>
          </div>
        </div>
      </header>

      {/* CORE CONTENT LAYOUT */}
      <div className="flex-1 grid grid-cols-1 lg:grid-cols-3 gap-6 p-6">
        
        {/* TRANSCRIPT PANEL (LEFT & CENTER) */}
        <div className="lg:col-span-2 border border-border bg-card rounded-xl flex flex-col h-[70vh] overflow-hidden">
          <div className="border-b border-border px-6 py-4 bg-muted/10 flex items-center justify-between">
            <h2 className="text-sm font-bold uppercase tracking-wider text-muted-foreground">Live Conversation Transcript</h2>
            
            {/* Override Controls trigger */}
            <div className="relative">
              <button
                onClick={() => setShowOverridePanel(!showOverridePanel)}
                className="text-xs text-indigo-400 hover:text-indigo-300 font-semibold cursor-pointer"
              >
                Speaker Override ⚙️
              </button>
              
              {showOverridePanel && (
                <div className="absolute right-0 mt-2 p-4 bg-card border border-border rounded-lg shadow-xl w-64 space-y-4 z-50">
                  <h3 className="text-xs font-bold text-foreground">Map Speaker Roles Manually</h3>
                  <form onSubmit={handleOverrideSubmit} className="space-y-3">
                    <div className="space-y-1">
                      <label className="text-[10px] uppercase font-bold text-muted-foreground">Candidate Tag</label>
                      <select
                        value={overrideCandTag}
                        onChange={(e) => setOverrideCandTag(e.target.value)}
                        className="w-full text-xs bg-background border border-border rounded p-1 text-muted-foreground"
                      >
                        <option value="SPEAKER_00">Speaker 00</option>
                        <option value="SPEAKER_01">Speaker 01</option>
                      </select>
                    </div>
                    <div className="space-y-1">
                      <label className="text-[10px] uppercase font-bold text-muted-foreground">Interviewer Tag</label>
                      <select
                        value={overrideIntTag}
                        onChange={(e) => setOverrideIntTag(e.target.value)}
                        className="w-full text-xs bg-background border border-border rounded p-1 text-muted-foreground"
                      >
                        <option value="SPEAKER_01">Speaker 01</option>
                        <option value="SPEAKER_00">Speaker 00</option>
                      </select>
                    </div>
                    <button
                      type="submit"
                      disabled={submittingOverride}
                      className="w-full text-xs py-1 rounded bg-indigo-600 text-white font-semibold cursor-pointer"
                    >
                      {submittingOverride ? "Updating..." : "Save Override"}
                    </button>
                  </form>
                </div>
              )}
            </div>
          </div>

          {/* Conversation Feed */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {store.transcripts.length === 0 ? (
              <div className="flex items-center justify-center h-full text-sm text-muted-foreground">
                Waiting for the meeting bot to admit and stream audio...
              </div>
            ) : (
              store.transcripts.map((seg, index) => (
                <div
                  key={index}
                  className={`flex flex-col max-w-[75%] ${
                    seg.speakerRole === "CANDIDATE" ? "ml-auto items-end" : "mr-auto items-start"
                  }`}
                >
                  <span className="text-[10px] font-bold text-muted-foreground mb-1 uppercase">
                    {seg.speakerRole} ({formatTime(Math.round(seg.startTime))})
                  </span>
                  <div className={`p-4 rounded-xl border ${
                    seg.speakerRole === "CANDIDATE"
                      ? "bg-indigo-600/10 text-indigo-100 border-indigo-500/25 rounded-tr-none"
                      : "bg-neutral-900 text-neutral-200 border-neutral-800 rounded-tl-none"
                  }`}>
                    {seg.text}
                  </div>
                </div>
              ))
            )}
            <div ref={transcriptEndRef} />
          </div>
        </div>

        {/* AI EVALUATIONS & WARNINGS (RIGHT SIDEBAR) */}
        <div className="space-y-6 flex flex-col">
          
          {/* CONFIDENCE INDEX */}
          <div className="p-6 border border-border bg-card rounded-xl space-y-4">
            <h2 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Role Identification Confidence</h2>
            <div className="space-y-3">
              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span>Candidate Confidence</span>
                  <span className="text-indigo-400 font-bold">{store.candidateConfidence.toFixed(0)}%</span>
                </div>
                <div className="w-full bg-neutral-900 h-2 rounded-full overflow-hidden border border-border">
                  <div
                    className="bg-indigo-600 h-full transition-all duration-500"
                    style={{ width: `${store.candidateConfidence}%` }}
                  />
                </div>
              </div>

              <div>
                <div className="flex justify-between text-xs font-semibold mb-1">
                  <span>Interviewer Confidence</span>
                  <span className="text-sky-400 font-bold">{store.interviewerConfidence.toFixed(0)}%</span>
                </div>
                <div className="w-full bg-neutral-900 h-2 rounded-full overflow-hidden border border-border">
                  <div
                    className="bg-sky-500 h-full transition-all duration-500"
                    style={{ width: `${store.interviewerConfidence}%` }}
                  />
                </div>
              </div>
            </div>
          </div>

          {/* ACTIVE EVALUATION */}
          <div className="p-6 border border-border bg-card rounded-xl space-y-4 flex-1 overflow-y-auto">
            <h2 className="text-xs font-bold uppercase tracking-wider text-muted-foreground">Live Assessment Cards</h2>
            
            {currentQuestion ? (
              <div className="space-y-4">
                <div className="p-4 border border-border bg-muted/10 rounded-lg space-y-2">
                  <div className="flex justify-between items-center">
                    <span className="text-[10px] font-bold uppercase text-indigo-400">{currentQuestion.type}</span>
                    <span className="text-[10px] font-bold uppercase text-amber-400">{currentQuestion.difficulty}</span>
                  </div>
                  <p className="text-sm font-semibold text-foreground">{currentQuestion.text}</p>
                </div>

                {currentQuestion.answer ? (
                  <div className="space-y-3">
                    <div className="flex justify-between items-center border-b border-border pb-2">
                      <span className="text-xs text-muted-foreground">Answer Score</span>
                      <span className="text-sm font-bold text-emerald-400">
                        {currentQuestion.answer.overallScore ? `${currentQuestion.answer.overallScore.toFixed(1)} / 10` : "Assessing..."}
                      </span>
                    </div>
                    
                    <p className="text-xs text-neutral-300 italic">"{currentQuestion.answer.text}"</p>
                  </div>
                ) : (
                  <div className="text-center py-6 text-xs text-muted-foreground">
                    Candidate is answering...
                  </div>
                )}
              </div>
            ) : (
              <div className="text-center py-20 text-xs text-muted-foreground">
                Waiting for the first question to be asked.
              </div>
            )}
          </div>

          {/* CHEATING LOGS WARNINGS */}
          <div className="p-6 border border-border bg-card rounded-xl space-y-4 max-h-[200px] overflow-y-auto">
            <h2 className="text-xs font-bold uppercase tracking-wider text-muted-foreground text-destructive">Behavior Security Flags</h2>
            
            {store.cheatingFlags.length === 0 ? (
              <p className="text-xs text-muted-foreground">No security warning flags detected.</p>
            ) : (
              <div className="space-y-2">
                {store.cheatingFlags.map((flag, index) => (
                  <div
                    key={index}
                    className="p-2 border border-destructive/20 bg-destructive/10 rounded text-xs text-destructive space-y-0.5"
                  >
                    <div className="font-bold">{flag.type} ({formatTime(Math.round(flag.timestamp))})</div>
                    <p className="text-[10px] text-destructive-foreground opacity-90">{flag.description}</p>
                  </div>
                ))}
              </div>
            )}
          </div>

        </div>

      </div>
    </div>
  )
}
