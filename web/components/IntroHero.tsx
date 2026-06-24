"use client";

import { motion } from "framer-motion";
import { useTremor } from "../lib/store";

export default function IntroHero() {
  const analyze = useTremor((s) => s.analyze);
  const buildMode = useTremor((s) => s.buildMode);

  return (
    <motion.div
      className="intro-hero"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
    >
      <div className="intro-card">
        <div className="intro-kicker">GitLab Orbit · live lifecycle graph</div>
        <h2>See what a merge request really touches — before it merges.</h2>
        <p>
          Tremor queries Orbit to compute a change&apos;s <b>blast radius</b>, predicts
          incident risk from the graph&apos;s <b>history</b>, and proposes a <b>safer
          split</b> that shrinks the blast.
        </p>
        <div className="intro-steps">
          <span><b>1</b> Detonate</span>
          <span><b>2</b> Read the risk &amp; history</span>
          <span><b>3</b> Apply the safer split</span>
        </div>
        {!buildMode && (
          <button className="btn detonate big" onClick={analyze}>
            ⚡ Detonate blast radius
          </button>
        )}
      </div>
    </motion.div>
  );
}
