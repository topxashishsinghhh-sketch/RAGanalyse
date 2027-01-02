/** Main App component with routing */
import { Routes, Route, Navigate } from 'react-router-dom';
import { AuthProvider, useAuth } from './context/AuthContext';
import { LoginPage } from './pages/auth/LoginPage';
import { RegisterPage } from './pages/auth/RegisterPage';
import { Layout } from './components/layout/Layout';
import { StudentDashboard } from './pages/student/StudentDashboard';
import { StaffDashboard } from './pages/staff/StaffDashboard';
import { AdminDashboard } from './pages/admin/AdminDashboard';
import { NoticeDetailPage } from './pages/notices/NoticeDetailPage';
import { NoticeCreatePage } from './pages/notices/NoticeCreatePage';
import { SearchPage } from './pages/SearchPage';
import { ProfilePage } from './pages/ProfilePage';
import { AdminUsersPage } from './pages/admin/AdminUsersPage';
import { AdminStructurePage } from './pages/admin/AdminStructurePage';
import { EvaluationPage } from './pages/admin/EvaluationPage';
import { StaffAssignmentsPage } from './pages/admin/StaffAssignmentsPage';
import { DeliveryReportPage } from './pages/admin/DeliveryReportPage';

function ProtectedRoute({ children, allowedRoles }: { children: React.ReactNode; allowedRoles?: string[] }) {
  const { user, isLoading } = useAuth();

  if (isLoading) {
    return (
      <div className="min-h-screen flex items-center justify-center">
        <div className="animate-spin rounded-full h-12 w-12 border-4 border-primary-500 border-t-transparent" />
      </div>
    );
  }

  if (!user) {
    return <Navigate to="/login" replace />;
  }

  if (allowedRoles && !allowedRoles.includes(user.role)) {
    return <Navigate to="/" replace />;
  }

  return <>{children}</>;
}

function AppRoutes() {
  const { user } = useAuth();

  return (
    <Routes>
      {/* Public routes */}
      <Route path="/login" element={user ? <Navigate to="/" replace /> : <LoginPage />} />
      <Route path="/register" element={user ? <Navigate to="/" replace /> : <RegisterPage />} />

      {/* Protected routes */}
      <Route
        element={
          <ProtectedRoute>
            <Layout />
          </ProtectedRoute>
        }
      >
        <Route path="/" element={<Navigate to={user?.role === 'admin' ? '/admin/dashboard' : user?.role === 'teacher' ? '/staff/dashboard' : '/dashboard'} replace />} />
        <Route
          path="/dashboard"
          element={
            <ProtectedRoute allowedRoles={['student']}>
              <StudentDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/staff/dashboard"
          element={
            <ProtectedRoute allowedRoles={['teacher', 'admin']}>
              <StaffDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/dashboard"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AdminDashboard />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/users"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AdminUsersPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/structure"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <AdminStructurePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/evaluation"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <EvaluationPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/staff-assignments"
          element={
            <ProtectedRoute allowedRoles={['admin']}>
              <StaffAssignmentsPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/admin/notices/:id/delivery"
          element={
            <ProtectedRoute allowedRoles={['admin', 'teacher']}>
              <DeliveryReportPage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/notices/create"
          element={
            <ProtectedRoute allowedRoles={['teacher', 'admin']}>
              <NoticeCreatePage />
            </ProtectedRoute>
          }
        />
        <Route
          path="/notices/:id"
          element={<NoticeDetailPage />}
        />
        <Route
          path="/search"
          element={<SearchPage />}
        />
        <Route
          path="/profile"
          element={<ProfilePage />}
        />
      </Route>

      {/* 404 */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}

export default function App() {
  return (
    <AuthProvider>
      <AppRoutes />
    </AuthProvider>
  );
}