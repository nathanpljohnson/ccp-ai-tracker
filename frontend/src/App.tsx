import React from 'react'
import { Routes, Route } from 'react-router-dom'
import { Home } from './pages/Home'
import { StatementDetail } from './pages/Statement'

export default function App() {
  return (
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/statement/:id" element={<StatementDetail />} />
    </Routes>
  )
}
