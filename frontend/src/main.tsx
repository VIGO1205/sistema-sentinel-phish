import React from 'react';
import ReactDOM from 'react-dom/client';
import App from './App';
import './styles.css';
import { ThemeProvider } from './Theme';
import './theme.css';
import './modals.css';
import { useT } from './i18n';
ReactDOM.createRoot(document.getElementById('root')!).render(<React.StrictMode><I18nProvider><ThemeProvider><App/></ThemeProvider></I18nProvider></React.StrictMode>);
