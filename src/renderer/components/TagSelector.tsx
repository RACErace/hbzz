import { useState } from "react";

interface TagSelectorProps {
  label: string;
  options: string[];
  selected: string[];
  onChange: (value: string[]) => void;
  placeholder: string;
}

export function TagSelector({
  label,
  options,
  selected,
  onChange,
  placeholder
}: TagSelectorProps) {
  const [query, setQuery] = useState("");

  const filtered = options.filter((option) =>
    option.toLowerCase().includes(query.trim().toLowerCase())
  );

  const toggle = (value: string) => {
    if (selected.includes(value)) {
      onChange(selected.filter((item) => item !== value));
      return;
    }
    onChange([...selected, value]);
  };

  return (
    <section className="glass-card selector-card">
      <div className="section-header">
        <div>
          <p className="eyebrow">{label}</p>
          <h3>{placeholder}</h3>
        </div>
        <span className="pill">{selected.length} 已选</span>
      </div>
      <input
        className="search-input"
        value={query}
        onChange={(event) => setQuery(event.target.value)}
        placeholder={`搜索${label}`}
      />
      <div className="chip-grid">
        {filtered.map((option) => {
          const active = selected.includes(option);
          return (
            <button
              key={option}
              type="button"
              className={`chip ${active ? "active" : ""}`}
              onClick={() => toggle(option)}
            >
              {option}
            </button>
          );
        })}
      </div>
    </section>
  );
}

