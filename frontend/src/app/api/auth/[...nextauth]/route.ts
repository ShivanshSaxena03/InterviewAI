import NextAuth, { NextAuthOptions } from "next-auth"
import GoogleProvider from "next-auth/providers/google"
import CredentialsProvider from "next-auth/providers/credentials"
import jwt from "jsonwebtoken"

const JWT_SECRET = process.env.JWT_SECRET || "supersecretjwtkeyforinterviewaiservice123!"

export const authOptions: NextAuthOptions = {
  providers: [
    GoogleProvider({
      clientId: process.env.GOOGLE_CLIENT_ID || "mock-google-client-id",
      clientSecret: process.env.GOOGLE_CLIENT_SECRET || "mock-google-client-secret",
    }),
    CredentialsProvider({
      name: "Demo Recruiter",
      credentials: {
        email: { label: "Email", type: "email", placeholder: "recruiter@example.com" },
        name: { label: "Name", type: "text", placeholder: "Demo Recruiter" },
      },
      async authorize(credentials) {
        if (!credentials?.email) return null
        
        // Mock a user registration/login on the backend or return immediately
        // NextAuth will serialize this user into the session token
        return {
          id: "demo-user-id-123",
          email: credentials.email,
          name: credentials.name || "Demo Recruiter",
          role: "ORGANIZATION_ADMIN",
          organizationId: "demo-org-id-456"
        }
      }
    })
  ],
  callbacks: {
    async jwt({ token, user }) {
      if (user) {
        token.id = user.id
        token.role = (user as any).role || "RECRUITER"
        token.organizationId = (user as any).organizationId || "demo-org-id-456"
      }
      return token
    },
    async session({ session, token }) {
      if (session.user) {
        (session.user as any).id = (token as any).id
        (session.user as any).role = (token as any).role
        (session.user as any).organizationId = (token as any).organizationId
        
        // Generate the shared API token signed with JWT_SECRET that FastAPI verifies
        const payload = {
          sub: (token as any).id,
          role: (token as any).role,
          orgId: (token as any).organizationId,
          email: session.user.email,
          name: session.user.name
        }
        
        // Sign using standard jsonwebtoken
        const apiToken = jwt.sign(payload, JWT_SECRET, { algorithm: "HS256" })
        ;(session as any).apiToken = apiToken
      }
      return session
    }
  },
  pages: {
    signIn: "/auth/signin",
  },
  session: {
    strategy: "jwt",
  },
  secret: process.env.NEXTAUTH_SECRET || "nextauthsecretkeyforlocalsignin321!"
}

const handler = NextAuth(authOptions)
export { handler as GET, handler as POST }
