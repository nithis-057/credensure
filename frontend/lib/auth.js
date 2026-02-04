import api from './axios';

// DEMO MODE: Use any email/password to login
// Set MOCK_AUTH to false when backend auth is ready
const MOCK_AUTH = true;

export const login = async (email, password) => {
    if (MOCK_AUTH) {
        await new Promise(resolve => setTimeout(resolve, 500));
        if (email && password) {
            const mockToken = 'demo_token_' + Date.now();
            if (typeof window !== 'undefined') {
                localStorage.setItem('token', mockToken);
            }
            return { id: 1, name: 'Demo User', email };
        }
        throw new Error('Invalid credentials');
    }

    const response = await api.post('/auth/login', { email, password });
    if (typeof window !== 'undefined') {
        localStorage.setItem('token', response.data.token);
    }
    return response.data.user;
};

export const logout = () => {
    if (typeof window !== 'undefined') {
        localStorage.removeItem('token');
        window.location.href = '/login';
    }
};

export const isAuthenticated = () => {
    if (typeof window !== 'undefined') {
        return !!localStorage.getItem('token');
    }
    return false;
};

export const getToken = () => {
    if (typeof window !== 'undefined') {
        return localStorage.getItem('token');
    }
    return null;
};
