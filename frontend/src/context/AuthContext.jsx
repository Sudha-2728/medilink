import { createContext, useEffect, useState } from 'react';
import { authAPI } from '../services/api';

// The hook that reads this context lives in ../hooks/useAuth.js, not here -
// this file exports only the context object and the AuthProvider component,
// so Vite's Fast Refresh can treat it as a component-only module. Exporting a
// hook alongside a component from the same file breaks Fast Refresh and
// causes stale-context crashes ("useAuth must be used within AuthProvider")
// after hot reloads.
export const AuthContext = createContext(null);

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const token = localStorage.getItem('authToken');
    const storedUser = localStorage.getItem('authUser');
    if (token && storedUser) {
      try {
        setUser(JSON.parse(storedUser));
      } catch {
        localStorage.removeItem('authUser');
      }
    }
    setLoading(false);
  }, []);

  const login = async (identifier, password, role) => {
    const data = await authAPI.login(identifier, password, role);
    localStorage.setItem('authToken', data.token);
    localStorage.setItem('authUser', JSON.stringify(data.user));
    setUser(data.user);
    return data.user;
  };

  const logout = () => {
    localStorage.removeItem('authToken');
    localStorage.removeItem('authUser');
    setUser(null);
  };

  const updateUser = (patch) => {
    setUser((prev) => {
      const next = { ...prev, ...patch };
      localStorage.setItem('authUser', JSON.stringify(next));
      return next;
    });
  };

  return (
    <AuthContext.Provider value={{ user, loading, login, logout, updateUser }}>
      {children}
    </AuthContext.Provider>
  );
}
