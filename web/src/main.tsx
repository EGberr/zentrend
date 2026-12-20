import "@fontsource-variable/anybody/standard.css";
import "@fontsource-variable/instrument-sans";
import { Component, lazy, type ReactNode, StrictMode, Suspense, useEffect } from "react";
import { createRoot } from "react-dom/client";
import { HeroHost } from "./hero/Host";
import { AppProvider, go, Link, useApp, useLocation } from "./lib/core";
import { useSmoothScroll } from "./lib/motion";
import Home from "./pages/Home";
import { Nav } from "./ui/Nav";
import { Footer } from "./ui/Page";
import "./style/base.css";
import "./style/home.css";
import "./style/pages.css";

const CategoryPage = lazy(() => import("./pages/Category"));
const TrendPage = lazy(() => import("./pages/Trend"));
const Trends = lazy(() => import("./pages/Trends"));
const Compare = lazy(() => import("./pages/Compare"));
const Brands = lazy(() => import("./pages/Brands"));
const Markets = lazy(() => import("./pages/Markets"));
const Ask = lazy(() => import("./pages/Ask"));
const Alerts = lazy(() => import("./pages/Alerts"));
const Sources = lazy(() => import("./pages/Sources"));

/** A page that fails must not take the menu down with it. `at` changes with the address, which clears the error. */
class Guard extends Component<{ at: string; message: ReactNode; children: ReactNode }, { failed: boolean }> {
  state = { failed: false };
  static getDerivedStateFromError() { return { failed: true }; }
  componentDidUpdate(p: { at: string }) { if (p.at !== this.props.at && this.state.failed) this.setState({ failed: false }); }
  render() { return this.state.failed ? this.props.message : this.props.children; }
}

/** Addresses of the previous version keep working. */
const MOVED: Record<string, string> = { radar: "/trends", opportunities: "/trends?view=leads", discover: "/trends?view=new" };

function App() {
  useSmoothScroll();
  const { L, data, byId, cats, error } = useApp();
  const [path] = useLocation().split("?"), [, a, b] = path.split("/");
  const moved = MOVED[a];
  useEffect(() => { if (moved) go(moved + (moved.includes("?") ? location.search.replace("?", "&") : location.search), true); }, [moved]);
  const title = a === "c" ? cats.get(b)?.en : a === "trend" ? byId.get(b)?.name : "";
  useEffect(() => { document.title = title ? `${title} | Zentrend` : "Zentrend"; }, [title]);
  if (error && !data) return (
    <section className="state full">
      <h1>{L("Le moteur local ne répond pas.", "The local engine is not answering.")}</h1>
      <p>{L("Relance Zentrend depuis le Dock ou le dossier Applications. La page se recharge dès qu'il répond.", "Restart Zentrend from the Dock or the Applications folder. This page reloads when it answers.")}</p>
    </section>
  );
  const stage = a === "" ? "home" : a === "c" ? "category" : a === "trend" ? "trend" : null;
  const known = stage === "category" ? !data || cats.has(b) : stage === "trend" ? !data || byId.has(b) : true;
  const page = (() => {
    switch (a) {
      case "": return <Home />;
      case "c": return <CategoryPage key={b} id={b} />;
      case "trend": return <TrendPage key={b} id={b} />;
      case "trends": return <Trends />;
      case "compare": return <Compare />;
      case "brands": return <Brands />;
      case "markets": return <Markets />;
      case "ask": return <Ask />;
      case "alerts": return <Alerts />;
      case "sources": return <Sources />;
    }
    return moved ? null : <section className="state full"><h1>{L("Rien à cette adresse.", "Nothing at this address.")}</h1><Link to="/" className="big-btn">{L("Retour à l'étagère", "Back to the shelf")}</Link></section>;
  })();
  return (
    <>
      <Nav />
      <main id="main">
        {stage && known && <HeroHost page={stage} id={b} />}
        <Guard at={path} message={<section className="state full"><h1>{L("Cette page a planté.", "This page crashed.")}</h1><button type="button" className="big-btn" onClick={() => location.reload()}>{L("Recharger", "Reload")}</button></section>}>
          <Suspense fallback={<div className="state" />}>{page}</Suspense>
        </Guard>
      </main>
      <Footer />
    </>
  );
}

createRoot(document.getElementById("root")!).render(<StrictMode><AppProvider><App /></AppProvider></StrictMode>);
