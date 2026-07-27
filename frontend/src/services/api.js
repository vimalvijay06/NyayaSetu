import axios from 'axios';

// API client pointing to Spring Boot backend or Python AI Service
const API = axios.create({
  baseURL: 'http://localhost:8080/api', // Spring Boot API Gateway
  headers: {
    'Content-Type': 'application/json',
  },
});

export const checkAiHealth = async () => {
  try {
    const res = await axios.get('http://localhost:8000/health');
    return res.data;
  } catch (err) {
    return { status: 'error', message: err.message };
  }
};

export default API;
