import React, { useEffect, useId, useRef, useState } from 'react';
import { HelpCircle } from 'lucide-react';

interface TermPopoverProps {
  term: string;
  explanation: string;
}

export const TermPopover: React.FC<TermPopoverProps> = ({ term, explanation }) => {
  const [open, setOpen] = useState(false);
  const wrapRef = useRef<HTMLDivElement | null>(null);
  const popoverId = useId();

  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === 'Escape') setOpen(false);
    };
    const onClickOutside = (e: MouseEvent) => {
      if (wrapRef.current && !wrapRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    };
    window.addEventListener('keydown', onKey);
    window.addEventListener('mousedown', onClickOutside);
    return () => {
      window.removeEventListener('keydown', onKey);
      window.removeEventListener('mousedown', onClickOutside);
    };
  }, [open]);

  return (
    <div className="term-popover-wrap" ref={wrapRef}>
      <button
        type="button"
        className="term-popover-trigger"
        aria-expanded={open}
        aria-controls={popoverId}
        onClick={() => setOpen((prev) => !prev)}
      >
        <HelpCircle size={12} aria-hidden="true" />
        <span>What does {term} mean?</span>
      </button>
      {open && (
        <div id={popoverId} role="dialog" aria-label={`${term} explanation`} className="term-popover-box">
          <strong style={{ color: 'var(--color-text-primary)', display: 'block', marginBottom: '4px' }}>
            {term}
          </strong>
          {explanation}
        </div>
      )}
    </div>
  );
};
