import { create } from "zustand"
import { TranscriptSegment, Question, CheatingFlag } from "@/types"

interface LiveInterviewState {
  status: string
  timeElapsedSeconds: number
  candidateConfidence: number
  interviewerConfidence: number
  overallScore: number
  transcripts: TranscriptSegment[]
  questions: Question[]
  cheatingFlags: CheatingFlag[]
  wsConnection: WebSocket | null

  // Actions
  initializeInterview: (data: {
    status: string
    timeElapsedSeconds: number
    candidateConfidence: number
    interviewerConfidence: number
    overallScore: number
    transcripts?: TranscriptSegment[]
    questions?: Question[]
    cheatingFlags?: CheatingFlag[]
  }) => void
  
  updateMetadata: (data: {
    status?: string
    timeElapsedSeconds?: number
    candidateConfidence?: number
    interviewerConfidence?: number
    overallScore?: number
  }) => void

  addTranscriptSegment: (segment: TranscriptSegment) => void
  setQuestions: (questions: Question[]) => void
  addCheatingFlag: (flag: CheatingFlag) => void
  setWsConnection: (ws: WebSocket | null) => void
  resetStore: () => void
}

export const useStore = create<LiveInterviewState>((set) => ({
  status: "SCHEDULED",
  timeElapsedSeconds: 0,
  candidateConfidence: 0.0,
  interviewerConfidence: 0.0,
  overallScore: 0.0,
  transcripts: [],
  questions: [],
  cheatingFlags: [],
  wsConnection: null,

  initializeInterview: (data) =>
    set({
      status: data.status,
      timeElapsedSeconds: data.timeElapsedSeconds,
      candidateConfidence: data.candidateConfidence,
      interviewerConfidence: data.interviewerConfidence,
      overallScore: data.overallScore,
      transcripts: data.transcripts || [],
      questions: data.questions || [],
      cheatingFlags: data.cheatingFlags || [],
    }),

  updateMetadata: (data) =>
    set((state) => ({
      status: data.status !== undefined ? data.status : state.status,
      timeElapsedSeconds:
        data.timeElapsedSeconds !== undefined
          ? data.timeElapsedSeconds
          : state.timeElapsedSeconds,
      candidateConfidence:
        data.candidateConfidence !== undefined
          ? data.candidateConfidence
          : state.candidateConfidence,
      interviewerConfidence:
        data.interviewerConfidence !== undefined
          ? data.interviewerConfidence
          : state.interviewerConfidence,
      overallScore:
        data.overallScore !== undefined ? data.overallScore : state.overallScore,
    })),

  addTranscriptSegment: (segment) =>
    set((state) => {
      // Prevent duplicates by checking ID
      const exists = state.transcripts.some((t) => t.id === segment.id)
      if (exists) return {}
      return { transcripts: [...state.transcripts, segment] }
    }),

  setQuestions: (questions) => set({ questions }),

  addCheatingFlag: (flag) =>
    set((state) => {
      const exists = state.cheatingFlags.some((f) => f.id === flag.id)
      if (exists) return {}
      return { cheatingFlags: [...state.cheatingFlags, flag] }
    }),

  setWsConnection: (ws) => set({ wsConnection: ws }),

  resetStore: () =>
    set({
      status: "SCHEDULED",
      timeElapsedSeconds: 0,
      candidateConfidence: 0.0,
      interviewerConfidence: 0.0,
      overallScore: 0.0,
      transcripts: [],
      questions: [],
      cheatingFlags: [],
      wsConnection: null,
    }),
}))
