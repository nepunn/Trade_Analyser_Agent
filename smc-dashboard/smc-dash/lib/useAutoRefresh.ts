// lib/useAutoRefresh.ts
'use client';

import { useState, useEffect } from 'react';
import { DashboardData } from './types';

export function useAutoRefresh(intervalMinutes: number = 5) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [lastUpdate, setLastUpdate] = useState<Date>(new Date());

  useEffect(() => {
    const fetchData = async () => {
      try {
        // Add timestamp to prevent caching
        const res = await fetch(`/dashboard_data.json?t=${Date.now()}`);
        const newData = await res.json();
        setData(newData);
        setLastUpdate(new Date());
        console.log('✅ Data refreshed at', new Date().toLocaleTimeString());
      } catch (error) {
        console.error('❌ Failed to refresh data:', error);
      }
    };

    // Fetch immediately
    fetchData();

    // Then fetch every X minutes
    const interval = setInterval(fetchData, intervalMinutes * 60 * 1000);

    return () => clearInterval(interval);
  }, [intervalMinutes]);

  return { data, lastUpdate };
}