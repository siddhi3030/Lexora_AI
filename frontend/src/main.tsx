import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { createBrowserRouter, RouterProvider } from 'react-router';
import { AppLayout } from './components/layout/AppLayout';
import { PublicLayout } from './components/layout/PublicLayout';
import { AuthProvider } from './contexts/AuthContext';
import { DocumentScanPage } from './routes/DocumentScanPage';
import { HomePage } from './routes/HomePage';
import './i18n/config';
import './styles/tokens.css';
import './styles/global.css';

const router = createBrowserRouter([
  {
    path: '/',
    element: <AppLayout />,
    children: [{ index: true, element: <HomePage /> }],
  },
  {
    // Not nested under AppLayout on purpose: that layout requires a logged-in
    // session for anything it renders, and Document Scan & Risk Flagging is
    // explicitly anonymous/no-login by design — see PublicLayout.tsx.
    path: '/scan',
    element: <PublicLayout />,
    children: [{ index: true, element: <DocumentScanPage /> }],
  },
]);

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <AuthProvider>
      <RouterProvider router={router} />
    </AuthProvider>
  </StrictMode>,
);
