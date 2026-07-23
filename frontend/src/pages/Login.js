import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "@/context/AuthContext";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { ScaleIcon, ShieldCheckIcon } from "lucide-react";
import { toast } from "sonner";

const LOGIN_BG =
  "https://images.unsplash.com/photo-1460574283810-2aab119d8511?crop=entropy&cs=srgb&fm=jpg&ixid=M3w4NjY2NzV8MHwxfHNlYXJjaHwyfHxhYnN0cmFjdCUyMGxlZ2FsJTIwYXJjaGl0ZWN0dXJlJTIwY2xlYW58ZW58MHx8fHwxNzg0ODAxMzE0fDA&ixlib=rb-4.1.0&q=85";

export default function Login() {
  const { login, formatApiErrorDetail } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (e) => {
    e.preventDefault();
    setLoading(true);
    try {
      await login(email, password);
      navigate("/");
    } catch (err) {
      toast.error(formatApiErrorDetail(err.response?.data?.detail) || err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen grid lg:grid-cols-2">
      {/* Left visual panel */}
      <div className="relative hidden lg:flex flex-col justify-between p-12 bg-navy overflow-hidden">
        <div
          className="absolute inset-0 opacity-20"
          style={{ backgroundImage: `url(${LOGIN_BG})`, backgroundSize: "cover", backgroundPosition: "center" }}
          aria-hidden="true"
        />
        <div className="absolute inset-0 bg-navy/80" aria-hidden="true" />
        <div className="relative z-10 flex items-center gap-3 text-white">
          <ScaleIcon className="w-7 h-7" aria-hidden="true" />
          <span className="font-serif text-2xl font-semibold tracking-tight">WorkLaw AI</span>
        </div>
        <div className="relative z-10 max-w-md">
          <h1 className="text-white font-serif text-5xl leading-tight font-semibold tracking-tight">
            L'accès à l'information en droit du travail français.
          </h1>
          <p className="text-white/70 mt-6 text-base leading-relaxed">
            Un assistant conversationnel qui s'appuie exclusivement sur des documents juridiques
            officiels et cite précisément ses sources.
          </p>
        </div>
        <div className="relative z-10 flex items-center gap-2 text-white/60 text-sm">
          <ShieldCheckIcon className="w-4 h-4" aria-hidden="true" />
          <span>Sources officielles · Code du travail · service-public.fr</span>
        </div>
      </div>

      {/* Right form panel */}
      <div className="flex items-center justify-center p-6 sm:p-12 bg-background">
        <div className="w-full max-w-sm">
          <div className="lg:hidden flex items-center gap-2 mb-8 text-navy">
            <ScaleIcon className="w-6 h-6" aria-hidden="true" />
            <span className="font-serif text-xl font-semibold">WorkLaw AI</span>
          </div>
          <h2 className="font-serif text-3xl font-semibold text-navy">Connexion</h2>
          <p className="text-muted-foreground mt-2 text-sm">
            Accédez à votre assistant juridique.
          </p>

          <form onSubmit={submit} className="mt-8 space-y-5" data-testid="login-form">
            <div className="space-y-2">
              <Label htmlFor="email">Adresse email</Label>
              <Input
                id="email"
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="vous@exemple.fr"
                data-testid="login-email-input"
              />
            </div>
            <div className="space-y-2">
              <Label htmlFor="password">Mot de passe</Label>
              <Input
                id="password"
                type="password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                data-testid="login-password-input"
              />
            </div>
            <Button
              type="submit"
              disabled={loading}
              className="w-full bg-brandred hover:bg-brandred-hover text-white rounded-sm h-11 transition-colors"
              data-testid="login-submit-button"
            >
              {loading ? "Connexion…" : "Se connecter"}
            </Button>
          </form>

          <p className="text-sm text-muted-foreground mt-6">
            Pas encore de compte ?{" "}
            <Link to="/register" className="text-citation-text font-medium hover:underline" data-testid="go-register-link">
              Créer un compte
            </Link>
          </p>
        </div>
      </div>
    </div>
  );
}
