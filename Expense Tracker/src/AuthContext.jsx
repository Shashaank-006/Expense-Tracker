import React, { createContext, useState, useEffect, useContext } from "react";
import { loginUser, registerUser, logoutUser as apiLogout, getProfile, updateProfile } from "./api";

export const AuthContext = createContext();

export const AuthProvider = ({ children }) => {
  const [user, setUser] = useState(() => {
    const savedUser = localStorage.getItem("finsight_user");
    return savedUser ? JSON.parse(savedUser) : null;
  });
  const [token, setToken] = useState(() => localStorage.getItem("access_token"));
  const [loading, setLoading] = useState(true);

  // Sync profile when authenticated
  const fetchUserProfile = async () => {
    const accessToken = localStorage.getItem("access_token");
    if (!accessToken) {
      setLoading(false);
      return;
    }
    try {
      const res = await getProfile();
      const profileData = {
        username: res.data.username,
        email: res.data.email,
        full_name: res.data.full_name || res.data.username,
        currency: res.data.currency || "INR",
        currency_symbol: res.data.currency_symbol || "₹",
        date_joined: res.data.date_joined,
      };
      setUser(profileData);
      localStorage.setItem("finsight_user", JSON.stringify(profileData));
    } catch (err) {
      console.error("Failed to fetch user profile", err);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchUserProfile();
  }, [token]);

  useEffect(() => {
    const handleAuthRefresh = (e) => {
      if (e.detail?.access) {
        setToken(e.detail.access);
      }
    };
    const handleAuthLogout = () => {
      setToken(null);
      setUser(null);
    };

    window.addEventListener('auth:refresh', handleAuthRefresh);
    window.addEventListener('auth:logout', handleAuthLogout);

    return () => {
      window.removeEventListener('auth:refresh', handleAuthRefresh);
      window.removeEventListener('auth:logout', handleAuthLogout);
    };
  }, []);

  const login = async (credentials) => {
    const res = await loginUser(credentials);
    const { access, refresh, user: userData } = res.data;

    localStorage.setItem("access_token", access);
    localStorage.setItem("refresh_token", refresh);
    
    const profile = {
      username: userData.username,
      email: userData.email,
      full_name: userData.full_name || userData.username,
      currency: userData.currency || "INR",
      currency_symbol: userData.currency_symbol || "₹",
    };

    localStorage.setItem("finsight_user", JSON.stringify(profile));
    setToken(access);
    setUser(profile);
    return profile;
  };

  const register = async (formData) => {
    const res = await registerUser(formData);
    return res.data;
  };

  const logout = () => {
    apiLogout();
    setToken(null);
    setUser(null);
  };

  const updateUserProfile = async (updatedFields) => {
    const res = await updateProfile(updatedFields);
    const updated = {
      ...user,
      email: res.data.email,
      full_name: res.data.full_name,
      currency: res.data.currency,
      currency_symbol: res.data.currency_symbol,
    };
    setUser(updated);
    localStorage.setItem("finsight_user", JSON.stringify(updated));
    return updated;
  };

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        isAuthenticated: !!token,
        loading,
        login,
        register,
        logout,
        updateUserProfile,
        refreshUserProfile: fetchUserProfile,
      }}
    >
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => useContext(AuthContext);
