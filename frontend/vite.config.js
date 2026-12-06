import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
	plugins: [react()],
	server: {
		proxy: {
			'/predict': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/protected-audio': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/voice-registry': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/translate': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/voice-clone-compare': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/otp': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/contact': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/users': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
			'/history': {
				target: 'http://127.0.0.1:8000',
				changeOrigin: true,
			},
		},
	},
})
