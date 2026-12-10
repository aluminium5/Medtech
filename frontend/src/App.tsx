import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'
import { Assess } from './pages/Assess'
import { Dashboard } from './pages/Dashboard'
import { Hospitals } from './pages/Hospitals'
import { Insurance } from './pages/Insurance'
import { Landing } from './pages/Landing'
import { Pipeline } from './pages/Pipeline'
import { Schemes } from './pages/Schemes'
import { Verify } from './pages/Verify'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/get-started" element={<Verify />} />
        <Route element={<Layout />}>
          <Route path="app" element={<Dashboard />} />
          <Route path="verify" element={<Navigate to="/get-started" replace />} />
          <Route path="insurance" element={<Insurance />} />
          <Route path="assess" element={<Assess />} />
          <Route path="schemes" element={<Schemes />} />
          <Route path="hospitals" element={<Hospitals />} />
          <Route path="pipeline" element={<Pipeline />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}
