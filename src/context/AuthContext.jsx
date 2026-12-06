import React, { createContext, useContext, useEffect, useState } from 'react';

const AuthContext = createContext(null);

/**
 * Syncs lightweight session display state on the Home Page with the Flask backend (/api/session).
 */
export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);

  useEffect(() => {
    let active = true;
    fetch('/api/session', { credentials: 'same-origin' })
      .then((res) => (res.ok ? res.json() : null))
      .then((data) => {
        if (active && data && data.authenticated && data.user) {
          setUser(data.user);
        }
      })
      .catch(() => {
        // Standalone Vite preview without Flask backend keeps guest buttons visible
      });
    return () => {
      active = false;
    };
  }, []);

  const logout = () => {
    window.location.href = '/logout';
  };

  return (
    <AuthContext.Provider value={{ user, logout }}>
      {children}
    </AuthContext.Provider>
  );
}

export function useAuth() {
  const ctx = useContext(AuthContext);
  if (!ctx) {
    throw new Error('useAuth must be used inside an AuthProvider');
  }
  return ctx;
}
