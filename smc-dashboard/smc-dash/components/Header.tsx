'use client';

import { useState, useEffect } from 'react';
import { useRouter, usePathname } from 'next/navigation';

export default function Header() {
  const router = useRouter();
  const pathname = usePathname();
  const [time, setTime] = useState('--:--:--');
  const [isMarketOpen, setIsMarketOpen] = useState(false);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [isScrolled, setIsScrolled] = useState(false);

  const handleLogoClick = () => {
    if (pathname === '/') {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      window.scrollTo({ top: 0, behavior: 'instant' });
      router.push('/');
    }
  };

  useEffect(() => {
    const tick = () => {
      const now = new Date();
      const h = String(now.getHours()).padStart(2, '0');
      const m = String(now.getMinutes()).padStart(2, '0');
      const s = String(now.getSeconds()).padStart(2, '0');
      setTime(`${h}:${m}:${s}`);
      const day = now.getDay();
      const mins = now.getHours() * 60 + now.getMinutes();
      setIsMarketOpen(day >= 1 && day <= 5 && mins >= 555 && mins <= 930);
    };
    tick();
    const id = setInterval(tick, 1000);
    return () => clearInterval(id);
  }, []);

  useEffect(() => {
    const saved = (localStorage.getItem('theme') as 'dark' | 'light') || 'dark';
    setTheme(saved);
    document.documentElement.classList.toggle('light', saved === 'light');
  }, []);

  useEffect(() => {
    const onScroll = () => setIsScrolled(window.scrollY > 10);
    window.addEventListener('scroll', onScroll, { passive: true });
    return () => window.removeEventListener('scroll', onScroll);
  }, []);

  const toggleTheme = () => {
    const next = theme === 'dark' ? 'light' : 'dark';
    setTheme(next);
    localStorage.setItem('theme', next);
    document.documentElement.classList.toggle('light', next === 'light');
  };

  return (
    <header className={`pro-header sticky top-0 z-50 ${isScrolled ? 'pro-header-scrolled' : ''}`}>
      <div className="container mx-auto px-6 lg:px-8 max-w-7xl">
        <div className="flex items-center justify-between h-16">

          {/* Brand */}
          <div className="flex items-center gap-4 flex-shrink-0">
            <div
              className="pro-logo-box"
              onClick={handleLogoClick}
              role="button"
              tabIndex={0}
              aria-label="Go to home"
              onKeyDown={e => e.key === 'Enter' && handleLogoClick()}
            >
              <svg width="22" height="22" viewBox="0 0 24 24" fill="none">
                <defs>
                  <linearGradient id="arrowGrad" x1="3" y1="3" x2="20" y2="20" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stopColor="#d4af37" />
                    <stop offset="100%" stopColor="#f59e0b" />
                  </linearGradient>
                  <linearGradient id="arrowGradLight" x1="3" y1="3" x2="20" y2="20" gradientUnits="userSpaceOnUse">
                    <stop offset="0%" stopColor="#fbbf24" />
                    <stop offset="100%" stopColor="#fde68a" />
                  </linearGradient>
                  <filter id="arrowGlow">
                    <feGaussianBlur stdDeviation="1.2" result="blur" />
                    <feMerge><feMergeNode in="blur" /><feMergeNode in="SourceGraphic" /></feMerge>
                  </filter>
                </defs>
                {/* Depth shadow */}
                <path
                  d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z"
                  fill="rgba(0,0,0,0.35)"
                  transform="translate(1,1)"
                />
                {/* Glow halo */}
                <path
                  d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z"
                  fill="rgba(212,175,55,0.18)"
                  filter="url(#arrowGlow)"
                />
                {/* Main arrow */}
                <path
                  d="M3 3l7.07 16.97 2.51-7.39 7.39-2.51L3 3z"
                  fill="url(#arrowGrad)"
                  stroke="rgba(212,175,55,0.4)"
                  strokeWidth="0.4"
                  strokeLinejoin="round"
                />
              </svg>
            </div>
            <div className="pro-divider-v" aria-hidden="true" />
            <div>
              <div className="pro-wordmark">SMC EQUITY</div>
              <div className="pro-subtitle">Smart Money Concepts · NSE</div>
            </div>
          </div>

          {/* Right controls */}
          <div className="flex items-center gap-5">

            {/* Market status */}
            <div className="pro-market-status" aria-label={isMarketOpen ? 'Market open' : 'Market closed'}>
              <span className={`pro-status-dot ${isMarketOpen ? 'dot-open' : 'dot-closed'}`} />
              <span>{isMarketOpen ? 'Market Open' : 'Closed'}</span>
            </div>

            {/* Clock */}
            <div className="pro-clock" aria-label="Current time IST">
              <span className="pro-time">{time}</span>
              <span className="pro-tz">IST</span>
            </div>

            <div className="pro-divider-v" aria-hidden="true" />

            {/* Theme toggle */}
            <button
              onClick={toggleTheme}
              className="pro-theme-btn"
              aria-label={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} mode`}
            >
              {theme === 'dark' ? (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <circle cx="12" cy="12" r="5" />
                  <path d="M12 1v2M12 21v2M4.22 4.22l1.42 1.42M18.36 18.36l1.42 1.42M1 12h2M21 12h2M4.22 19.78l1.42-1.42M18.36 5.64l1.42-1.42" />
                </svg>
              ) : (
                <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" aria-hidden="true">
                  <path d="M21 12.79A9 9 0 1111.21 3 7 7 0 0021 12.79z" />
                </svg>
              )}
            </button>

            {/* Version */}
            <span className="pro-version hidden sm:inline">v2.4</span>

          </div>
        </div>
      </div>
    </header>
  );
}
