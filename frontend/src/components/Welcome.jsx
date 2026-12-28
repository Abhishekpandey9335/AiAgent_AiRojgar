const IDEAS = [
  ["Find jobs", "Java fresher jobs in Noida"],
  ["Plan my career", "How do I become a backend developer?"],
  ["Prepare", "Give me a DSA roadmap"],
  ["Resume help", "Give me resume tips for freshers"],
];

export default function Welcome({ name, onPick }) {
  return (
    <div className="welcome">
      <span className="avatar big">AR</span>
      <h1>Welcome to Ai Rojgar</h1>
      <p className="hello">Hi {name}, how can I help you today?</p>
      <p>Ask anything, or attach a resume, document, screenshot or link with the + button.</p>
      <div className="ideas">
        {IDEAS.map(([title, question]) => (
          <button type="button" key={title} onClick={() => onPick(question)}>
            <b>{title}</b><span>{question}</span>
          </button>
        ))}
      </div>
    </div>
  );
}
