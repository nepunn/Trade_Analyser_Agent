'use client';

import Link from 'next/link';
import { usePathname } from 'next/navigation';

export default function Navigation() {
  const pathname = usePathname();

  const tabs = [
    { name: 'Home',  href: '/' },
    { name: 'Arena', href: '/arena' },
    { name: 'About', href: '/about' },
  ];

  return (
    <nav className="pro-nav">
      <div className="container mx-auto px-6 lg:px-8 max-w-7xl">
        <div className="flex items-center gap-0.5 py-1.5">
          {tabs.map(tab => {
            const isActive = pathname === tab.href;
            return (
              <Link
                key={tab.name}
                href={tab.href}
                className={`pro-nav-link ${isActive ? 'pro-nav-active' : ''}`}
                aria-current={isActive ? 'page' : undefined}
              >
                {tab.name}
              </Link>
            );
          })}
        </div>
      </div>
    </nav>
  );
}
