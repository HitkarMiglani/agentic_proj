import { StrictMode, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes, useNavigate } from "react-router-dom";
import { Layout } from "./components/Layout";
import { ToastProvider } from "./components/feedback";
import { Account } from "./pages/Account";
import { Facts } from "./pages/Facts";
import { Home } from "./pages/Home";
import { JobDetail } from "./pages/JobDetail";
import { NewJob } from "./pages/NewJob";
import { NotFound } from "./pages/NotFound";
import { Profile } from "./pages/Profile";
import { SignIn } from "./pages/SignIn";
import { Workspace } from "./pages/Workspace";
import "./styles.css";

function SessionWatcher() {
  const navigate = useNavigate();
  useEffect(() => {
    const out = () => navigate("/sign-in");
    window.addEventListener("knap:signed-out", out);
    return () => window.removeEventListener("knap:signed-out", out);
  }, [navigate]);
  return null;
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <ToastProvider>
        <SessionWatcher />
        <Routes>
          <Route path="/sign-in" element={<SignIn />} />
          <Route element={<Layout />}>
            <Route path="/" element={<Home />} />
            <Route path="/profile" element={<Profile />} />
            <Route path="/profile/facts" element={<Facts />} />
            <Route path="/jobs/new" element={<NewJob />} />
            <Route path="/jobs/:id" element={<JobDetail />} />
            <Route path="/resumes/:id" element={<Workspace />} />
            <Route path="/account" element={<Account />} />
          </Route>
          <Route path="*" element={<NotFound />} />
        </Routes>
      </ToastProvider>
    </BrowserRouter>
  </StrictMode>,
);
