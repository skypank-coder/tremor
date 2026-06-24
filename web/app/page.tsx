"use client";

import { AnimatePresence, motion } from "framer-motion";
import { useEffect } from "react";
import DemoSection from "../components/DemoSection";
import {
  DemoHeader,
  Footer,
  Hero,
  HowItWorks,
  Nav,
  Problem,
  Solution,
  Stack,
} from "../components/Landing";
import { useTremor } from "../lib/store";

export default function Page() {
  const init = useTremor((s) => s.init);
  const toast = useTremor((s) => s.toast);

  useEffect(() => {
    init();
  }, [init]);

  return (
    <div className="page">
      <Nav />
      <Hero />
      <Problem />
      <HowItWorks />

      <section id="demo" className="section demo-section">
        <DemoHeader />
        <DemoSection />
      </section>

      <Solution />
      <Stack />
      <Footer />

      <AnimatePresence>
        {toast && (
          <motion.div
            className="toast"
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: 20 }}
          >
            {toast}
          </motion.div>
        )}
      </AnimatePresence>
    </div>
  );
}
