import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { useForm, useFieldArray } from 'react-hook-form';
import { useMutation } from 'react-query';
import toast from 'react-hot-toast';
import { 
  PlusIcon, 
  MinusIcon, 
  InformationCircleIcon,
  ArrowLeftIcon 
} from '@heroicons/react/24/outline';
import { campaignAPI, createCampaignPayload } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

const aspectRatioOptions = [
  { value: 'square', label: 'Square (1:1)', description: 'Instagram posts, Facebook posts' },
  { value: 'story', label: 'Story (9:16)', description: 'Instagram/Facebook Stories, TikTok' },
  { value: 'landscape', label: 'Landscape (16:9)', description: 'YouTube thumbnails, Facebook cover' },
  { value: 'portrait', label: 'Portrait (4:5)', description: 'Pinterest pins, Instagram photos' },
];

const regionOptions = [
  'North America',
  'Europe',
  'Asia Pacific',
  'Latin America',
  'Middle East & Africa',
  'Global',
];

const languageOptions = [
  { code: 'en', name: 'English' },
  { code: 'es', name: 'Spanish' },
  { code: 'fr', name: 'French' },
  { code: 'de', name: 'German' },
  { code: 'it', name: 'Italian' },
  { code: 'pt', name: 'Portuguese' },
  { code: 'ja', name: 'Japanese' },
  { code: 'ko', name: 'Korean' },
  { code: 'zh', name: 'Chinese' },
];

export default function CreateCampaign() {
  const navigate = useNavigate();
  const [currentStep, setCurrentStep] = useState(1);
  const [campaignId, setCampaignId] = useState(null);
  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadLoading, setUploadLoading] = useState(false);
  const [uploadedAssets, setUploadedAssets] = useState([]);
  const totalSteps = 4;

  const { register, control, handleSubmit, watch, formState: { errors } } = useForm({
    defaultValues: {
      products: [{ name: '', category: '', description: '', price: '', currency: 'USD' }],
      targetRegion: '',
      targetAudience: {
        ageRange: '',
        gender: '',
        interests: '',
        location: '',
      },
      campaign_id: campaignId,
      existing_assets: uploadedAssets,
      frontend_campaign_id: campaignId,
      campaignMessage: '',
      aspectRatios: ['square', 'story', 'landscape'],
      language: 'en',
      additionalLanguages: [],
      generateMissing: true,
      forceRegenerate: false,
    },
  });

  const { fields, append, remove } = useFieldArray({
    control,
    name: 'products',
  });

  useEffect(() => {
    // Generate a unique campaign ID (UUID v4)
    const generateCampaignId = () => {
      return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, function(c) {
        const r = Math.random() * 16 | 0;
        const v = c === 'x' ? r : (r & 0x3 | 0x8);
        return v.toString(16);
      });
    };
    
    setCampaignId(generateCampaignId());
  }, []);

  const validateFile = (file) => {
    const allowedTypes = ['image/jpeg', 'image/jpg', 'image/png'];
    const maxSize = 10 * 1024 * 1024; // 10MB limit

    if (!allowedTypes.includes(file.type)) {
      throw new Error('Only JPG and PNG files are allowed');
    }
    
    if (file.size > maxSize) {
      throw new Error('File size must be less than 10MB');
    }
    
    return true;
  };

  const handleFileSelect = async (event) => {
    const file = event.target.files[0];
    if (!file) return;

    try {
      validateFile(file);
      
      if (!campaignId) {
        throw new Error('Campaign ID not generated yet. Please try again.');
      }
      
      setSelectedFile(file);
      
      // Auto-upload the file
      console.log('Auto-uploading file:', file.name);
      const uploadResult = await uploadAssetToS3(file, campaignId);
      
      // Add to uploaded assets list
      setUploadedAssets(prev => [...prev, {
        id: uploadResult.asset_id || Date.now(),
        filename: file.name,
        url: uploadResult.url,
        size: file.size,
        campaignId: campaignId
      }]);
      
      console.log('File uploaded successfully:', uploadResult);
      
    } catch (error) {
      alert(error.message);
      event.target.value = ''; // Reset file input on error
      setSelectedFile(null);
    }
  };

  const uploadAssetToS3 = async (file, campaignId) => {
  const formData = new FormData();
  formData.append('file', file);
  
  try {
    // Add campaign_id as query parameter in the URL
    const response = await fetch(`${process.env.REACT_APP_API_URL}/assets/upload?campaign_id=${campaignId}`, {
      method: 'POST',
      body: formData,
    });
    
    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Upload failed: ${response.status} ${errorText}`);
    }
    
    const result = await response.json();
    return result;
  } catch (error) {
    console.error('Upload error:', error);
    throw new Error(`Failed to upload asset: ${error.message}`);
  }
};

  const removeUploadedAsset = (assetId) => {
    setUploadedAssets(prev => prev.filter(asset => asset.id !== assetId));
  };

  const createCampaignMutation = useMutation(
    (data) => campaignAPI.createCampaign(createCampaignPayload(data)),
    {
      onSuccess: (response) => {
        toast.success('Campaign created successfully!');
        navigate(`/campaigns/${response.data.campaign_id}`);
      },
      onError: (error) => {
        toast.error(error.response?.data?.detail || 'Failed to create campaign');
      },
    }
  );

  const onSubmit = (data) => {
    if (data.targetAudience.interests) {
      data.targetAudience.interests = data.targetAudience.interests
        .split(',')
        .map(interest => interest.trim())
        .filter(Boolean);
    }
    data.campaign_id = campaignId;
    data.existing_assets = uploadedAssets;
    data.frontend_campaign_id = campaignId;
    console.log('Submitting campaign data:', data);

    createCampaignMutation.mutate(data);
  };

  const nextStep = () => {
    if (currentStep < totalSteps) {
      setCurrentStep(currentStep + 1);
    }
  };

  const prevStep = () => {
    if (currentStep > 1) {
      setCurrentStep(currentStep - 1);
    }
  };

  const watchedValues = watch();

  const StepIndicator = () => (
    <div className="mb-8">
      <div className="flex items-center justify-center">
        {[1, 2, 3, 4].map((step) => (
          <React.Fragment key={step}>
            <div
              className={`flex items-center justify-center w-8 h-8 rounded-full text-sm font-medium ${
                step <= currentStep
                  ? 'bg-blue-600 text-white'
                  : 'bg-gray-200 text-gray-600'
              }`}
            >
              {step}
            </div>
            {step < totalSteps && (
              <div
                className={`w-16 h-1 mx-2 ${
                  step < currentStep ? 'bg-blue-600' : 'bg-gray-200'
                }`}
              />
            )}
          </React.Fragment>
        ))}
      </div>
      <div className="text-center mt-4">
        <h2 className="text-lg font-medium text-gray-900">
          Step {currentStep}: {getStepTitle(currentStep)}
        </h2>
      </div>
    </div>
  );

  const getStepTitle = (step) => {
    const titles = {
      1: 'Products',
      2: 'Target Audience',
      3: 'Campaign Details',
      4: 'Review & Create',
    };
    return titles[step] || '';
  };

  return (
    <div className="max-w-4xl mx-auto">
      <div className="mb-8">
        <div className="flex items-center mb-4">
          <button
            onClick={() => navigate('/campaigns')}
            className="mr-4 p-2 text-gray-400 hover:text-gray-600"
          >
            <ArrowLeftIcon className="h-5 w-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Create New Campaign</h1>
            <p className="mt-1 text-sm text-gray-600">
              Generate AI-powered creative assets for your social media campaigns
            </p>
          </div>
        </div>
      </div>

      <div className="card">
        <StepIndicator />

        <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">
          {currentStep === 1 && (
            <div className="space-y-6">
              <div className="flex items-center justify-between">
                <h3 className="text-lg font-medium text-gray-900">Products</h3>
                <button
                  type="button"
                  onClick={() => append({ name: '', category: '', description: '', price: '', currency: 'USD' })}
                  className="btn-secondary inline-flex items-center"
                >
                  <PlusIcon className="h-4 w-4 mr-1" />
                  Add Product
                </button>
              </div>

              {fields.map((field, index) => (
                <div key={field.id} className="border border-gray-200 rounded-lg p-4">
                  <div className="flex items-center justify-between mb-4">
                    <h4 className="text-sm font-medium text-gray-900">
                      Product {index + 1}
                    </h4>
                    {fields.length > 1 && (
                      <button
                        type="button"
                        onClick={() => remove(index)}
                        className="text-red-600 hover:text-red-800"
                      >
                        <MinusIcon className="h-4 w-4" />
                      </button>
                    )}
                  </div>

                  <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
                    <div>
                      <label className="form-label">Product Name *</label>
                      <input
                        {...register(`products.${index}.name`, { required: 'Product name is required' })}
                        type="text"
                        className="form-input"
                        placeholder="e.g., EcoBottle Pro"
                      />
                      {errors.products?.[index]?.name && (
                        <p className="mt-1 text-sm text-red-600">{errors.products[index].name.message}</p>
                      )}
                    </div>

                    <div>
                      <label className="form-label">Category *</label>
                      <input
                        {...register(`products.${index}.category`, { required: 'Category is required' })}
                        type="text"
                        className="form-input"
                        placeholder="e.g., sustainable drinkware"
                      />
                      {errors.products?.[index]?.category && (
                        <p className="mt-1 text-sm text-red-600">{errors.products[index].category.message}</p>
                      )}
                    </div>

                    <div className="sm:col-span-2">
                      <label className="form-label">Description</label>
                      <textarea
                        {...register(`products.${index}.description`)}
                        rows={2}
                        className="form-input"
                        placeholder="Brief description of the product..."
                      />
                    </div>

                    <div>
                      <label className="form-label">Price</label>
                      <input
                        {...register(`products.${index}.price`)}
                        type="number"
                        step="0.01"
                        className="form-input"
                        placeholder="29.99"
                      />
                    </div>

                    <div>
                      <label className="form-label">Currency</label>
                      <select {...register(`products.${index}.currency`)} className="form-input">
                        <option value="USD">USD</option>
                        <option value="EUR">EUR</option>
                        <option value="GBP">GBP</option>
                        <option value="JPY">JPY</option>
                      </select>
                    </div>
                  </div>
                </div>
              ))}

              <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
                <div className="flex">
                  <InformationCircleIcon className="h-5 w-5 text-blue-400" />
                  <div className="ml-3">
                    <p className="text-sm text-blue-700">
                      You need at least 2 products to create a campaign. Each product will generate assets across all selected aspect ratios.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          {currentStep === 2 && (
            <div className="space-y-6">
              <h3 className="text-lg font-medium text-gray-900">Target Audience</h3>

              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
                <div>
                  <label className="form-label">Target Region *</label>
                  <select 
                    {...register('targetRegion', { required: 'Target region is required' })}
                    className="form-input"
                  >
                    <option value="">Select region...</option>
                    {regionOptions.map(region => (
                      <option key={region} value={region}>{region}</option>
                    ))}
                  </select>
                  {errors.targetRegion && (
                    <p className="mt-1 text-sm text-red-600">{errors.targetRegion.message}</p>
                  )}
                </div>

                <div>
                  <label className="form-label">Age Range *</label>
                  <input
                    {...register('targetAudience.ageRange', { required: 'Age range is required' })}
                    type="text"
                    className="form-input"
                    placeholder="e.g., 25-35"
                  />
                  {errors.targetAudience?.ageRange && (
                    <p className="mt-1 text-sm text-red-600">{errors.targetAudience.ageRange.message}</p>
                  )}
                </div>

                <div>
                  <label className="form-label">Gender</label>
                  <select {...register('targetAudience.gender')} className="form-input">
                    <option value="">All genders</option>
                    <option value="male">Male</option>
                    <option value="female">Female</option>
                    <option value="non-binary">Non-binary</option>
                  </select>
                </div>

                <div>
                  <label className="form-label">Location</label>
                  <input
                    {...register('targetAudience.location')}
                    type="text"
                    className="form-input"
                    placeholder="e.g., Urban areas, Suburban"
                  />
                </div>

                <div className="sm:col-span-2">
                  <label className="form-label">Interests</label>
                  <input
                    {...register('targetAudience.interests')}
                    type="text"
                    className="form-input"
                    placeholder="e.g., sustainability, fitness, outdoor activities (comma-separated)"
                  />
                  <p className="mt-1 text-xs text-gray-500">
                    Separate multiple interests with commas
                  </p>
                </div>
              </div>
            </div>
          )}

          {currentStep === 3 && (
            <div className="space-y-6">
              <h3 className="text-lg font-medium text-gray-900">Campaign Details</h3>

              <div>
                <label className="form-label">Campaign Message *</label>
                <textarea
                  {...register('campaignMessage', { 
                    required: 'Campaign message is required',
                    minLength: { value: 10, message: 'Message must be at least 10 characters' }
                  })}
                  rows={3}
                  className="form-input"
                  placeholder="e.g., Stay hydrated sustainably with our eco-friendly bottle collection"
                />
                {errors.campaignMessage && (
                  <p className="mt-1 text-sm text-red-600">{errors.campaignMessage.message}</p>
                )}
              </div>
              <div>
                <label className="form-label">Upload existing asset.</label>
                <div className="space-y-3">
                  {/* Show campaign ID for reference */}
                  {campaignId && (
                    <div className="text-xs text-gray-500">
                      Campaign ID: {campaignId}
                    </div>
                  )}
                  
                  <input
                    type="file"
                    className="form-input"
                    accept=".jpg,.jpeg,.png,image/jpeg,image/png"
                    onChange={handleFileSelect}
                    disabled={!campaignId}
                  />
                  
                  {/* Display uploaded assets */}
                  {uploadedAssets.length > 0 && (
                    <div className="mt-4">
                      <h4 className="font-medium mb-2">Uploaded Assets:</h4>
                      <div className="space-y-2">
                        {uploadedAssets.map((asset) => (
                          <div key={asset.id} className="flex items-center justify-between bg-gray-50 p-2 rounded">
                            <span className="text-sm">{asset.filename}</span>
                            <button
                              type="button"
                              onClick={() => removeUploadedAsset(asset.id)}
                              className="text-red-600 hover:text-red-800 text-sm"
                            >
                              Remove
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
                
                <p className="mt-1 text-xs text-gray-500">
                  Files will be uploaded automatically when selected. JPG/PNG only, max 10MB.
                  {!campaignId && ' (Generating campaign ID...)'}
                </p>
              </div>

              <div>
                <label className="form-label">Aspect Ratios *</label>
                <div className="mt-2 space-y-2">
                  {aspectRatioOptions.map((option) => (
                    <label key={option.value} className="flex items-start">
                      <input
                        {...register('aspectRatios')}
                        type="checkbox"
                        value={option.value}
                        className="mt-1 h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <div className="ml-3">
                        <div className="text-sm font-medium text-gray-700">{option.label}</div>
                        <div className="text-xs text-gray-500">{option.description}</div>
                      </div>
                    </label>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-1 gap-6 sm:grid-cols-2">
                <div>
                  <label className="form-label">Primary Language</label>
                  <select {...register('language')} className="form-input">
                    {languageOptions.map(lang => (
                      <option key={lang.code} value={lang.code}>{lang.name}</option>
                    ))}
                  </select>
                </div>

                <div>
                  <label className="form-label">Options</label>
                  <div className="mt-2 space-y-2">
                    <label className="flex items-center">
                      <input
                        {...register('generateMissing')}
                        type="checkbox"
                        className="h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="ml-2 text-sm text-gray-700">Generate missing assets</span>
                    </label>
                    <label className="flex items-center">
                      <input
                        {...register('forceRegenerate')}
                        type="checkbox"
                        className="h-4 w-4 text-blue-600 border-gray-300 rounded focus:ring-blue-500"
                      />
                      <span className="ml-2 text-sm text-gray-700">Force regenerate all assets</span>
                    </label>
                  </div>
                </div>
              </div>
            </div>
          )}

          {currentStep === 4 && (
            <div className="space-y-6">
              <h3 className="text-lg font-medium text-gray-900">Review & Create</h3>

              <div className="bg-gray-50 rounded-lg p-6 space-y-4">
                <div>
                  <h4 className="font-medium text-gray-900 mb-2">Products ({watchedValues.products?.length || 0})</h4>
                  <div className="space-y-2">
                    {watchedValues.products?.map((product, index) => (
                      <div key={index} className="text-sm text-gray-600">
                        • {product.name} - {product.category}
                        {product.price && ` ($${product.price} ${product.currency})`}
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-medium text-gray-900 mb-2">Target Audience</h4>
                  <div className="text-sm text-gray-600 space-y-1">
                    <div>Region: {watchedValues.targetRegion}</div>
                    <div>Age Range: {watchedValues.targetAudience?.ageRange}</div>
                    {watchedValues.targetAudience?.gender && (
                      <div>Gender: {watchedValues.targetAudience.gender}</div>
                    )}
                    {watchedValues.targetAudience?.location && (
                      <div>Location: {watchedValues.targetAudience.location}</div>
                    )}
                    {watchedValues.targetAudience?.interests && (
                      <div>Interests: {watchedValues.targetAudience.interests}</div>
                    )}
                  </div>
                </div>

                <div>
                  <h4 className="font-medium text-gray-900 mb-2">Campaign Message</h4>
                  <p className="text-sm text-gray-600">{watchedValues.campaignMessage}</p>
                </div>

                <div>
                  <h4 className="font-medium text-gray-900 mb-2">Generation Settings</h4>
                  <div className="text-sm text-gray-600 space-y-1">
                    <div>Aspect Ratios: {watchedValues.aspectRatios?.join(', ')}</div>
                    <div>Language: {languageOptions.find(lang => lang.code === watchedValues.language)?.name}</div>
                    <div>Generate Missing: {watchedValues.generateMissing ? 'Yes' : 'No'}</div>
                    <div>Force Regenerate: {watchedValues.forceRegenerate ? 'Yes' : 'No'}</div>
                  </div>
                </div>
              </div>

              <div className="bg-blue-50 border border-blue-200 rounded-md p-4">
                <div className="flex">
                  <InformationCircleIcon className="h-5 w-5 text-blue-400" />
                  <div className="ml-3">
                    <p className="text-sm text-blue-700">
                      This campaign will generate approximately{' '}
                      {(watchedValues.products?.length || 0) * (watchedValues.aspectRatios?.length || 0)} assets{' '}
                      using AI. Processing typically takes 2-5 minutes.
                    </p>
                  </div>
                </div>
              </div>
            </div>
          )}

          <div className="flex justify-between pt-6 border-t border-gray-200">
            <button
              type="button"
              onClick={prevStep}
              className={`btn-secondary ${currentStep === 1 ? 'invisible' : ''}`}
            >
              Previous
            </button>

            {currentStep < totalSteps ? (
              <button
                type="button"
                onClick={nextStep}
                className="btn-primary"
              >
                Next
              </button>
            ) : (
              <button
                type="submit"
                disabled={createCampaignMutation.isLoading}
                className="btn-primary inline-flex items-center"
              >
                {createCampaignMutation.isLoading && (
                  <LoadingSpinner size="sm" className="mr-2" />
                )}
                Create Campaign
              </button>
            )}
          </div>
        </form>
      </div>
    </div>
  );
}
