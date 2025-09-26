import axios from 'axios';

const api = axios.create({
  baseURL: process.env.REACT_APP_API_URL || '/api/v1',
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use(
  (config) => {
    return config;
  },
  (error) => {
    return Promise.reject(error);
  }
);

api.interceptors.response.use(
  (response) => {
    return response;
  },
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    
    if (error.response?.status === 401) {
      console.log('Unauthorized access');
    } else if (error.response?.status >= 500) {
      console.error('Server error occurred');
    }
    
    return Promise.reject(error);
  }
);

export const healthAPI = {
  getHealth: () => api.get('/health'),
  getDetailedHealth: () => api.get('/health/detailed'),
  getMonitoring: () => api.get('/health/monitoring'),
};

export const campaignAPI = {
  // Get all campaigns
  getCampaigns: (params = {}) => {
    const { limit = 10, offset = 0 } = params;
    return api.get(`/campaigns?limit=${limit}&offset=${offset}`);
  },
  getCampaign: (id) => api.get(`/campaigns/${id}`),
  
  createCampaign: (campaignData) => api.post('/campaigns', campaignData),
  
  deleteCampaign: (id) => api.delete(`/campaigns/${id}`),
};

export const assetAPI = {
  uploadAsset: (campaignId, file) => {
    const formData = new FormData();
    formData.append('file', file);
    
    return api.post(`/assets/upload?campaign_id=${campaignId}`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    });
  },
  
  getCampaignAssets: (campaignId) => api.get(`/assets/${campaignId}`),
  
  getStorageStats: () => api.get('/storage/stats'),

  downloadAsset: (campaign_id, s3_key) => api.get(`/assets/${campaign_id}/download/${s3_key}`, { responseType: 'blob' }),

  getPresignedUploadURL: (campaign_id, s3_key) => 
    api.get(`/assets/${campaign_id}/presigned-url/${s3_key}`),
};

export const createCampaignPayload = (formData) => {
  return {
    brief: {
      products: formData.products.map(product => ({
        name: product.name,
        category: product.category,
        description: product.description,
        price: product.price ? parseFloat(product.price) : null,
        currency: product.currency || 'USD',
      })),
      target_region: formData.targetRegion,
      target_audience: {
        age_range: formData.targetAudience.ageRange,
        gender: formData.targetAudience.gender,
        interests: formData.targetAudience.interests || [],
        location: formData.targetAudience.location,
      },
      campaign_message: formData.campaignMessage,
      aspect_ratios: formData.aspectRatios || ['square', 'story', 'landscape'],
      language: formData.language || 'en',
      additional_languages: formData.additionalLanguages || [],
    },
    generate_missing: formData.generateMissing !== false,
    force_regenerate: formData.forceRegenerate === true,
    existing_assets: formData.existingAssets || [],
    frontend_campaign_id: formData.frontend_campaign_id || null,
    campaign_id: formData.campaign_id || null,
  };
};

export default api;
