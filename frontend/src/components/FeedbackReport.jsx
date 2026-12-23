
import {
  MessageCircle,
  ShieldCheck,
  HeartHandshake,
  CheckCircle2,
  ArrowUpRight,
  BookOpen,
  Info,
} from "lucide-react";

const categoryIcons = {
  Communication: MessageCircle,
  Consent: ShieldCheck,
  Dignity: HeartHandshake,
};

const assessmentClasses = {
  Demonstrated: "demonstrated",
  Developing: "developing",
  "Needs attention": "attention",
  "Not observed": "not-observed",
};

export default function FeedbackReport({
  feedback,
}) {
  if (!feedback) {
    return (
      <div className="panel">
        Feedback is currently unavailable.
      </div>
    );
  }

  if (!feedback.available) {
    return (
      <div className="panel feedback-unavailable">
        <Info size={24} />

        <div>
          <h2>{feedback.summary}</h2>
          <p>{feedback.takeaway}</p>
        </div>
      </div>
    );
  }

  return (
    <div className="feedback-report">

      <div className="feedback-intro">
        <div className="eyebrow">
          PERSONALISED LEARNING FEEDBACK
        </div>

        <h2>Your communication review</h2>

        <p className="muted">
          {feedback.summary}
        </p>
      </div>

      <div className="feedback-categories">
        {feedback.categories.map((item) => {
          const Icon =
            categoryIcons[item.category] ||
            BookOpen;

          return (
            <article
              className="panel feedback-card"
              key={item.category}
            >
              <div className="feedback-card-header">
                <div className="feedback-category">
                  <div className="feedback-icon">
                    <Icon size={21} />
                  </div>

                  <h3>{item.category}</h3>
                </div>

                <span
                  className={`assessment ${
                    assessmentClasses[item.assessment]
                    || "not-observed"
                  }`}
                >
                  {item.assessment}
                </span>
              </div>

              <p className="feedback-observation">
                {item.observation}
              </p>

              {item.evidence.length > 0 && (
                <div className="evidence-box">
                  <div className="evidence-label">
                    FROM YOUR CONVERSATION
                  </div>

                  {[...new Set(item.evidence)].map(
                    (quote, index) => (
                      <blockquote key={index}>
                        “{quote}”
                      </blockquote>
                    )
                  )}
                </div>
              )}

              <div className="next-step">
                <ArrowUpRight size={17} />

                <div>
                  <strong>Next step</strong>
                  <p>{item.next_step}</p>
                </div>
              </div>
            </article>
          );
        })}
      </div>

      <div className="feedback-overview">

        <div className="panel">
          <h3 className="overview-heading">
            <CheckCircle2 size={20} />
            What went well
          </h3>

          {feedback.strengths.length > 0 ? (
            <ul className="feedback-list">
              {feedback.strengths.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">
              Further practice is needed to
              demonstrate these skills.
            </p>
          )}
        </div>

        <div className="panel">
          <h3 className="overview-heading">
            <ArrowUpRight size={20} />
            Focus for next time
          </h3>

          {feedback.improvements.length > 0 ? (
            <ul className="feedback-list">
              {feedback.improvements.map((item) => (
                <li key={item}>{item}</li>
              ))}
            </ul>
          ) : (
            <p className="muted">
              Continue practising consistent,
              respectful communication.
            </p>
          )}
        </div>
      </div>

      <div className="learning-takeaway">
        <BookOpen size={24} />

        <div>
          <h3>Key learning takeaway</h3>
          <p>{feedback.takeaway}</p>
        </div>
      </div>

      <p className="feedback-disclaimer">
        <Info size={14} />
        {feedback.disclaimer}
      </p>
    </div>
  );
}
