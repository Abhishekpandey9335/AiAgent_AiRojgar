const HELP = ["💼 Find job opportunities", "🎓 Explore internships", "📈 Get career strategies",
  "📖 Learn new skills", "📄 Improve your resume"];

export default function Welcome() {
  return (
    <div className="msg bot">
      <span className="avatar small">A</span>
      <div className="content">
        <p className="hi">Hello! 👋 How can I help you with your career plans today?</p>
        <div className="help">
          <b>You can ask me about:</b>
          <ul>{HELP.map((h) => <li key={h}>{h}</li>)}</ul>
          <p>Just tell me what you need! 🚀</p>
        </div>
      </div>
    </div>
  );
}
