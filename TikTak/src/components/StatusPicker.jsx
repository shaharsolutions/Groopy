import { useCallback, useLayoutEffect, useRef, useState } from 'react';
import { createPortal } from 'react-dom';

/**
 * StatusPicker - Custom Popover Status Selector
 * 
 * Replaces native HTML dropdowns with a premium, colored popover menu.
 */
export default function StatusPicker({ currentStatus, statuses, statusColors, onChange, disabled }) {
  const [isOpen, setIsOpen] = useState(false);
  const triggerRef = useRef(null);
  const popoverRef = useRef(null);

  const dismiss = useCallback(() => {
    setIsOpen(false);
    triggerRef.current.focus({ preventScroll: true });
  }, []);

  useLayoutEffect(() => {
    if (!isOpen) return;

    const popover = popoverRef.current;
    const trigger = triggerRef.current.getBoundingClientRect();
    const { offsetWidth: width, offsetHeight: height } = popover;
    const { clientWidth, clientHeight } = document.documentElement;
    const gutter = 8;
    const gap = 6;
    const below = clientHeight - trigger.bottom - gap;
    const above = trigger.top - gap;
    const preferredTop = height > below && above > below
      ? above - height
      : trigger.bottom + gap;
    const top = Math.max(gutter, Math.min(preferredTop, clientHeight - height - gutter));
    const left = Math.max(gutter, Math.min(trigger.right - width, clientWidth - width - gutter));
    popover.style.setProperty('--status-picker-top', `${top}px`);
    popover.style.setProperty('--status-picker-left', `${left}px`);
    popover.querySelector('button')?.focus({ preventScroll: true });

    const handleKeyDown = (e) => {
      if (e.key === 'Escape') dismiss();
    };
    const handleScroll = (e) => {
      if (e.target !== popover) dismiss();
    };

    window.addEventListener('keydown', handleKeyDown);
    window.addEventListener('resize', dismiss);
    window.addEventListener('scroll', handleScroll, true);
    return () => {
      window.removeEventListener('keydown', handleKeyDown);
      window.removeEventListener('resize', dismiss);
      window.removeEventListener('scroll', handleScroll, true);
    };
  }, [dismiss, isOpen]);

  const handleSelect = (status) => {
    dismiss();
    onChange(status);
  };

  const currentColorClass = statusColors[currentStatus] || 'badge-frozen';
  const allAvailableStatuses = statuses.includes(currentStatus) ? statuses : [...statuses, currentStatus];

  return (
    <div className="status-picker" style={{ display: 'inline-block' }}>
      <button
        ref={triggerRef}
        type="button"
        onClick={() => setIsOpen(open => !open)}
        aria-expanded={isOpen}
        className={`badge ${currentColorClass}`}
        style={{
          cursor: disabled ? 'not-allowed' : 'pointer',
          padding: '6px 12px',
          fontSize: '0.8rem',
          fontWeight: '600',
          display: 'inline-flex',
          alignItems: 'center',
          gap: '6px',
          transition: 'all 0.2s ease',
          outline: 'none',
          boxShadow: 'var(--shadow-sm)'
        }}
        disabled={disabled}
      >
        <span>{currentStatus}</span>
        {!disabled && <span style={{ fontSize: '0.6rem', opacity: 0.7 }}>▼</span>}
      </button>

      {isOpen && createPortal(
        <>
          <div
            className="status-picker-backdrop"
            onClick={(e) => {
              e.stopPropagation();
              dismiss();
            }}
          />

          <div ref={popoverRef} className="status-picker-popover" onClick={(e) => e.stopPropagation()}>
            {allAvailableStatuses.map(st => {
              const colorClass = statusColors[st] || 'badge-frozen';
              const isSelected = st === currentStatus;
              return (
                <button
                  key={st}
                  type="button"
                  onClick={() => handleSelect(st)}
                  className={`badge ${colorClass}`}
                  style={{
                    width: '100%',
                    padding: '8px 10px',
                    fontSize: '0.75rem',
                    textAlign: 'center',
                    cursor: 'pointer',
                    border: isSelected ? '2px solid var(--primary)' : '1px solid transparent',
                    opacity: 1,
                    transform: isSelected ? 'scale(1.02)' : 'none',
                    fontWeight: isSelected ? '700' : '600',
                    transition: 'all 0.15s ease',
                    boxShadow: isSelected ? 'var(--shadow-sm)' : 'none'
                  }}
                >
                  {st}
                </button>
              );
            })}
          </div>
        </>,
        document.body
      )}
    </div>
  );
}
