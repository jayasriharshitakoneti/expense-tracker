import React from 'react';
import { render, screen, act } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { AuthProvider } from '../AuthContext';
import { useAuth } from '../../hooks/useAuth';

// Mock axios
jest.mock('axios');
const mockedAxios = axios as jest.Mocked<typeof axios>;

// Test component that uses the auth context
const TestComponent = () => {
  const { user, isAuthenticated, login, register, logout } = useAuth();
  
  return (
    <div>
      <div data-testid="is-authenticated">{isAuthenticated.toString()}</div>
      {user && <div data-testid="user-email">{user.email}</div>}
      <button
        data-testid="login-button"
        onClick={() => login('test@example.com', 'password')}
      >
        Login
      </button>
      <button
        data-testid="register-button"
        onClick={() => register('test@example.com', 'password', 'Test', 'User')}
      >
        Register
      </button>
      <button data-testid="logout-button" onClick={logout}>
        Logout
      </button>
    </div>
  );
};

describe('AuthContext', () => {
  beforeEach(() => {
    // Clear all mocks and localStorage before each test
    jest.clearAllMocks();
    localStorage.clear();
    
    // Reset axios defaults
    delete mockedAxios.defaults.headers.common['Authorization'];
  });

  test('provides authentication context', () => {
    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    );
    
    expect(screen.getByTestId('is-authenticated')).toHaveTextContent('false');
  });

  test('logs in successfully', async () => {
    const mockUser = {
      id: '1',
      email: 'test@example.com',
      first_name: 'Test',
      last_name: 'User',
    };
    
    // Mock login API call
    mockedAxios.post.mockResolvedValueOnce({
      data: { access_token: 'fake-token' }
    });
    
    // Mock get user API call
    mockedAxios.get.mockResolvedValueOnce({
      data: mockUser
    });
    
    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    );
    
    const user = userEvent.setup();
    await user.click(screen.getByTestId('login-button'));
    
    // Check if axios was called with correct parameters
    expect(mockedAxios.post).toHaveBeenCalledWith('/api/auth/login', {
      email: 'test@example.com',
      password: 'password'
    });
    
    // Wait for async operations to complete
    await act(async () => {
      await new Promise(resolve => setTimeout(resolve, 0));
    });
    
    // Check if user is authenticated
    expect(screen.getByTestId('is-authenticated')).toHaveTextContent('true');
    expect(screen.getByTestId('user-email')).toHaveTextContent('test@example.com');
  });

  test('registers and logs in successfully', async () => {
    const mockUser = {
      id: '1',
      email: 'test@example.com',
      first_name: 'Test',
      last_name: 'User',
    };
    
    // Mock register API call
    mockedAxios.post.mockResolvedValueOnce({});
    
    // Mock login API call (called after successful registration)
    mockedAxios.post.mockResolvedValueOnce({
      data: { access_token: 'fake-token' }
    });
    
    // Mock get user API call
    mockedAxios.get.mockResolvedValueOnce({
      data: mockUser
    });
    
    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    );
    
    const user = userEvent.setup();
    await user.click(screen.getByTestId('register-button'));
    
    // Check if axios was called with correct parameters
    expect(mockedAxios.post).toHaveBeenCalledWith('/api/auth/register', {
      email: 'test@example.com',
      password: 'password',
      first_name: 'Test',
      last_name: 'User'
    });
    
    // Wait for async operations to complete
    await act(async () => {
      await new Promise(resolve => setTimeout(resolve, 0));
    });
    
    // Check if user is authenticated
    expect(screen.getByTestId('is-authenticated')).toHaveTextContent('true');
    expect(screen.getByTestId('user-email')).toHaveTextContent('test@example.com');
  });

  test('logs out successfully', async () => {
    const mockUser = {
      id: '1',
      email: 'test@example.com',
      first_name: 'Test',
      last_name: 'User',
    };
    
    // Set initial authenticated state
    localStorage.setItem('token', 'fake-token');
    mockedAxios.defaults.headers.common['Authorization'] = 'Bearer fake-token';
    
    // Mock get user API call
    mockedAxios.get.mockResolvedValueOnce({
      data: mockUser
    });
    
    render(
      <AuthProvider>
        <TestComponent />
      </AuthProvider>
    );
    
    // Wait for initial auth check to complete
    await act(async () => {
      await new Promise(resolve => setTimeout(resolve, 0));
    });
    
    // Verify user is authenticated
    expect(screen.getByTestId('is-authenticated')).toHaveTextContent('true');
    expect(screen.getByTestId('user-email')).toHaveTextContent('test@example.com');
    
    const user = userEvent.setup();
    await user.click(screen.getByTestId('logout-button'));
    
    // Check if user is logged out
    expect(screen.getByTestId('is-authenticated')).toHaveTextContent('false');
    expect(screen.queryByTestId('user-email')).not.toBeInTheDocument();
    
    // Check if token was removed from localStorage
    expect(localStorage.getItem('token')).toBeNull();
    
    // Check if authorization header was removed
    expect(mockedAxios.defaults.headers.common['Authorization']).toBeUndefined();
  });
});