import { useEffect, useRef, useState } from "react";
import { api } from "../api/client";
import type { SearchResultItem } from "../api/types";

interface Props {
  onSelectPost: (postId: number) => void;
  onSelectJurisdiction: (jurisdictionId: number) => void;
  onSelectPerson: (personId: number) => void;
}

export default function SearchBar({ onSelectPost, onSelectJurisdiction, onSelectPerson }: Props) {
  const [query, setQuery] = useState("");
  const [results, setResults] = useState<SearchResultItem[]>([]);
  const [open, setOpen] = useState(false);
  const debounceRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  useEffect(() => {
    if (debounceRef.current) clearTimeout(debounceRef.current);
    if (query.trim().length === 0) {
      setResults([]);
      return;
    }
    debounceRef.current = setTimeout(async () => {
      try {
        const items = await api.search(query);
        setResults(items);
        setOpen(true);
      } catch {
        setResults([]);
      }
    }, 250);
    return () => {
      if (debounceRef.current) clearTimeout(debounceRef.current);
    };
  }, [query]);

  function handleSelect(item: SearchResultItem) {
    setOpen(false);
    setQuery("");
    if (item.result_type === "post") onSelectPost(item.id);
    else if (item.result_type === "person") onSelectPerson(item.id);
    else onSelectJurisdiction(item.id);
  }

  return (
    <div className="search-bar">
      <input
        type="search"
        placeholder="Search by name, area, PIN code, or designation..."
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        onFocus={() => results.length > 0 && setOpen(true)}
      />
      {open && results.length > 0 && (
        <ul className="search-bar__results">
          {results.map((item) => (
            <li key={`${item.result_type}-${item.id}`}>
              <button onClick={() => handleSelect(item)}>
                <span className="search-bar__type">{item.result_type}</span>
                {item.label}
                {item.subtitle && <span className="search-bar__subtitle"> -- {item.subtitle}</span>}
              </button>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
