import React from "react";
import QuestionPracticeWorkspace from "../components/QuestionPracticeWorkspace";

const HR_TOPICS = [
  "Self-Introduction",
  "Strengths & Weaknesses",
  "Career Goals",
  "Situational",
  "Behavioral",
  "Communication",
];

export default function HrInterviewPage() {
  return (
    <QuestionPracticeWorkspace
      category="hr"
      title="HR & Behavioral Interview Preparation"
      subtitle="Practice introductions, strengths, career goals, and communication scenarios scored for clarity and STAR structure."
      topics={HR_TOPICS}
      tipsBanner={
        <span>
          <strong>STAR Framework:</strong> Structure behavioral stories with <strong>Situation</strong>,{" "}
          <strong>Task</strong>, <strong>Action</strong>, and measurable <strong>Result</strong>. Our NLP evaluator
          automatically checks for STAR signals.
        </span>
      }
    />
  );
}
