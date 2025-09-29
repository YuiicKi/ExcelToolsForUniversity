import { createRouter, createWebHistory } from 'vue-router'
import CompareView from '../views/CompareView.vue'
import TemplateFillView from '../views/TemplateFillView.vue'
import MixView from '../views/MixView.vue'
import GpaCalculateView from '../views/GpaCalculateView.vue'

const router = createRouter({
  history: createWebHistory(import.meta.env.BASE_URL),
  routes: [
    {
      path: '/',
      name: 'compare',
      component: CompareView,
    },
    {
      path: '/template-fill',
      name: 'template-fill',
      component: TemplateFillView,
    },
    {
      path: '/mix',
      name: 'mix',
      component: MixView,
    },
    {
      path: '/gpa-calculate',
      name: 'gpa-calculate',
      component: GpaCalculateView,
    },
    {
      path: '/about',
      name: 'about',
      // route level code-splitting
      // this generates a separate chunk (About.[hash].js) for this route
      // which is lazy-loaded when the route is visited.
      component: () => import('../views/AboutView.vue'),
    },
  ],
})

export default router
