export interface User {
  id: string
  email: string
  name?: string
  image?: string
  role: "PLATFORM_ADMIN" | "ORGANIZATION_ADMIN" | "RECRUITER"
  organizationId?: string
}

export interface Organization {
  id: string
  name: string
  logoUrl?: string
  stripeId?: string
  subscriptionPlan: "FREE" | "PRO" | "ENTERPRISE"
}

export interface Candidate {
  id: string
  name: string
  email: string
  phone?: string
  resumeUrl?: string
  resumeText?: string
  skills: string[]
  experience?: any
  projects?: any
}

export interface Interview {
  id: string
  organizationId: string
  recruiterId: string
  candidateId: string
  roleApplied: string
  requiredSkills: string[]
  meetLink: string
  scheduledAt: string
  status: "SCHEDULED" | "JOINING" | "WAITING" | "RECORDING" | "PROCESSING" | "COMPLETED" | "FAILED"
  recordingUrl?: string
  reportUrl?: string
  startedAt?: string
  endedAt?: string
  durationSeconds?: number
  timeElapsedSeconds: number
  candidateConfidence: number
  interviewerConfidence: number
  recruiterOverride: boolean
  overallScore: number
  recommendation?: "STRONG_HIRE" | "HIRE" | "BORDERLINE" | "REJECT"
  recommendationReason?: string
  candidate?: Candidate
}

export interface TranscriptSegment {
  id: string
  interviewId: string
  startTime: number
  endTime: number
  speakerTag: string
  speakerRole: "CANDIDATE" | "INTERVIEWER" | "UNKNOWN"
  text: string
  createdAt: string
}

export interface Answer {
  id: string
  questionId: string
  text: string
  startTime: number
  endTime: number
  technicalAccuracy?: number
  depthOfKnowledge?: number
  communication?: number
  confidence?: number
  problemSolving?: number
  clarity?: number
  relevance?: number
  practicalExp?: number
  industryReadiness?: number
  overallScore?: number
  strengths: string[]
  weaknesses: string[]
  missedPoints: string[]
  improvement: string[]
}

export interface Question {
  id: string
  interviewId: string
  text: string
  type: string
  difficulty: "EASY" | "MEDIUM" | "HARD"
  startTime: number
  endTime: number
  answer?: Answer
}

export interface CheatingFlag {
  id: string
  interviewId: string
  type: "SUSPICIOUS_PAUSE" | "COMPLEXITY_SHIFT" | "READING_PATTERN" | "COPY_PASTE"
  description: string
  timestamp: number
  confidence: number
  createdAt: string
}

export interface CommunicationScore {
  id: string
  interviewId: string
  confidence: number
  speechQuality: number
  fillersUsed: string[]
  clarity: number
  professionalism: number
  grammar: number
  overallCommScore: number
}

export interface Report {
  id: string
  interviewId: string
  pdfUrl: string
  resumeMatchScore: number
  skillMatchScore: number
  missingSkills: string[]
  redFlags: string[]
  consistencyScore: number
  generatedAt: string
}

export interface AnalyticsOverview {
  totalInterviews: number
  avgCandidateScore: number
  hiringTrends: Array<{ date: string; score: number; count: number }>
  topSkills: Array<{ name: string; count: number }>
  commonWeaknesses: string[]
  interviewSuccessRate: number
  recruiterPerformance: Array<{ name: string; interviews: number; avgRating: number }>
  monthlyAnalytics: Array<{ month: string; interviews: number; avgScore: number }>
}
