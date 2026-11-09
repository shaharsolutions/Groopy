import { createClient } from '@supabase/supabase-js';

const supabaseUrl = import.meta.env.VITE_SUPABASE_URL || 'https://roam-server.shaharsolutions.com/groopy-api';
const supabaseAnonKey = import.meta.env.VITE_SUPABASE_ANON_KEY || 'eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6Imdyb29weS1oZXR6bmVyIiwicm9sZSI6ImFub24iLCJpYXQiOjE3NzUxMDM2ODEsImV4cCI6MjA5MDY3OTY4MX0.BO2xsQ49Poqsc0XuN0mrFdNcA5RoTuKajVbSmsZKWCY';

export const supabase = createClient(supabaseUrl, supabaseAnonKey);
