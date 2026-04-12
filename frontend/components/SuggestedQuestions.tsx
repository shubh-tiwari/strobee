import { SUGGESTED_QUESTIONS } from "@/lib/constants";

interface Props {
  onSelect: (question: string) => void;
}

export default function SuggestedQuestions({ onSelect }: Props) {
  return (
    <div className="px-4 pb-2 flex flex-wrap gap-1.5">
      {SUGGESTED_QUESTIONS.map((q, i) => (
        <button key={i} onClick={() => onSelect(q)}
          className="bg-white border border-slate-200 rounded-full px-3 py-1.5 text-xs text-slate-600 font-medium hover:border-indigo-300 hover:text-indigo-600 transition-colors">
          {q}
        </button>
      ))}
    </div>
  );
}
