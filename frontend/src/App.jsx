import React, { useState } from 'react';
import Home from './pages/Home';

function App() {
  const [currentWorkflow, setCurrentWorkflow] = useState(null);

  return (
    <div className="App">
      <Home onSelectWorkflow={(wf) => setCurrentWorkflow(wf)} />
    </div>
  );
}

export default App;
