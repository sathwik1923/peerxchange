"use client"

import { useRouter } from "next/navigation"
import { AuthLayout } from "@/components/auth/AuthLayout"
import { RegisterForm } from "@/components/auth/RegisterForm"

export default function RegisterPage() {
  const router = useRouter()

  const handleRegisterSuccess = () => {
    router.push("/dashboard")
  }

  return (
    <AuthLayout
      title="Create Account"
      subtitle="Join the decentralized communication network"
    >
      <RegisterForm onSuccess={handleRegisterSuccess} />
    </AuthLayout>
  )
}
