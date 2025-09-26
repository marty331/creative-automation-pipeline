import React from 'react';
import { useParams, useNavigate, Link } from 'react-router-dom';
import { useQuery, useMutation } from 'react-query';
import toast from 'react-hot-toast';
import { 
  ArrowLeftIcon,
  ClockIcon,
  CheckCircleIcon,
  XCircleIcon,
  ExclamationTriangleIcon,
  DocumentArrowDownIcon,
  TrashIcon,
  ArrowPathIcon
} from '@heroicons/react/24/outline';
import { campaignAPI, assetAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

export default function CampaignDetail() {
  const { id } = useParams();
  const navigate = useNavigate();

  const { data: campaignData, isLoading, error, refetch } = useQuery(
    ['campaign', id],
    () => {
      const data = campaignAPI.getCampaign(id);
      return data;
    },
    {
      refetchInterval: (data) => {
        return data?.data?.status === 'processing' ? 5000 : 30000;
      },
    }
  );

  const { isLoading: assetsLoading } = useQuery(
    ['campaignAssets', id],
    () => assetAPI.getCampaignAssets(id),
    {
      enabled: !!id,
    }
  );

  const getAsset = async (campaignId, s3Key) => {
    try {
      const response = await assetAPI.getPresignedUploadURL(campaignId, s3Key);
      window.open(response.data.presigned_url, '_blank');
      return response.data;
    } catch (error) {
      toast.error('Failed to download asset');
      console.error('Download asset error:', error);
      throw error;
    }
  }

  const deleteCampaignMutation = useMutation(
    () => campaignAPI.deleteCampaign(id),
    {
      onSuccess: () => {
        toast.success('Campaign deleted successfully');
        navigate('/campaigns');
      },
      onError: (error) => {
        toast.error(error.response?.data?.detail || 'Failed to delete campaign');
      },
    }
  );

  const campaign = campaignData?.data;
  console.log('Campaign data:', campaign);

  const getStatusIcon = (status) => {
    const iconProps = { className: "h-5 w-5" };
    
    switch (status) {
      case 'completed':
        return <CheckCircleIcon {...iconProps} className="h-5 w-5 text-green-500" />;
      case 'processing':
        return <ClockIcon {...iconProps} className="h-5 w-5 text-blue-500 animate-spin" />;
      case 'pending':
        return <ClockIcon {...iconProps} className="h-5 w-5 text-yellow-500" />;
      case 'failed':
        return <XCircleIcon {...iconProps} className="h-5 w-5 text-red-500" />;
      default:
        return <ExclamationTriangleIcon {...iconProps} className="h-5 w-5 text-gray-500" />;
    }
  };

  const getStatusBadge = (status) => {
    const statusClasses = {
      completed: 'status-completed',
      processing: 'status-processing',
      pending: 'status-pending',
      failed: 'status-failed',
    };
    
    return (
      <span className={statusClasses[status] || 'badge'}>
        {status.charAt(0).toUpperCase() + status.slice(1)}
      </span>
    );
  };

  const formatDate = (dateString) => {
    try {
      return new Date(dateString).toLocaleString();
    } catch {
      return 'Invalid date';
    }
  };

  const handleDeleteCampaign = () => {
    if (window.confirm('Are you sure you want to delete this campaign? This action cannot be undone.')) {
      deleteCampaignMutation.mutate();
    }
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  if (error || !campaign) {
    return (
      <div className="text-center py-12">
        <div className="text-red-600 mb-4">
          {error?.response?.status === 404 ? 'Campaign not found' : 'Failed to load campaign'}
        </div>
        <div className="space-x-4">
          <button onClick={() => refetch()} className="btn-secondary">
            Retry
          </button>
          <Link to="/campaigns" className="btn-primary">
            Back to Campaigns
          </Link>
        </div>
      </div>
    );
  }

  const getProgressPercentage = () => {
    if (campaign.status === 'completed') return 100;
    if (campaign.status === 'failed') return 0;
    if (campaign.status === 'processing') {
      // Estimate progress based on time elapsed
      const elapsed = Date.now() - new Date(campaign.created_at).getTime();
      const estimatedTotal = 180000; // 3 minutes estimated
      return Math.min(90, (elapsed / estimatedTotal) * 100);
    }
    return 0;
  };

  const getComplianceScore = (checks) => {
    if (!checks || checks.length === 0) return null;
    const avgScore = checks.reduce((sum, check) => sum + check.score, 0) / checks.length;
    return (avgScore * 100).toFixed(0);
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <div className="flex items-center space-x-4">
          <button
            onClick={() => navigate('/campaigns')}
            className="p-2 text-gray-400 hover:text-gray-600"
          >
            <ArrowLeftIcon className="h-5 w-5" />
          </button>
          <div>
            <h1 className="text-2xl font-bold text-gray-900">Campaign Details</h1>
            <p className="text-sm text-gray-500">ID: {campaign.campaign_id}</p>
          </div>
        </div>

        <div className="flex items-center space-x-3">
          <button
            onClick={() => refetch()}
            className="btn-secondary inline-flex items-center"
          >
            <ArrowPathIcon className="h-4 w-4 mr-2" />
            Refresh
          </button>
          <button
            onClick={handleDeleteCampaign}
            disabled={deleteCampaignMutation.isLoading}
            className="btn-secondary text-red-600 hover:text-red-700 hover:bg-red-50 inline-flex items-center"
          >
            <TrashIcon className="h-4 w-4 mr-2" />
            Delete
          </button>
        </div>
      </div>

      <div className="card">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center space-x-3">
            {getStatusIcon(campaign.status)}
            <div>
              <h2 className="text-lg font-medium text-gray-900">Campaign Status</h2>
              <div className="flex items-center space-x-2 mt-1">
                {getStatusBadge(campaign.status)}
              </div>
            </div>
          </div>
          
          {campaign.status === 'processing' && (
            <div className="w-48">
              <div className="progress-bar">
                <div 
                  className="progress-bar-fill transition-all duration-1000" 
                  style={{ width: `${getProgressPercentage()}%` }}
                />
              </div>
            </div>
          )}
        </div>

        {campaign.error_message && (
          <div className="bg-red-50 border border-red-200 rounded-md p-3">
            <div className="flex">
              <XCircleIcon className="h-5 w-5 text-red-400" />
              <div className="ml-3">
                <h4 className="text-sm font-medium text-red-800">Error</h4>
                <div className="mt-1 text-sm text-red-700">
                  {campaign.error_message}
                </div>
              </div>
            </div>
          </div>
        )}

        <div className="grid grid-cols-2 md:grid-cols-4 gap-4 mt-6">
          <div>
            <dt className="text-sm font-medium text-gray-500">Created</dt>
            <dd className="mt-1 text-sm text-gray-900">{formatDate(campaign.created_at)}</dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Processing Time</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {campaign.total_processing_time > 0 
                ? `${campaign.total_processing_time.toFixed(1)}s`
                : '-'
              }
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Estimated Cost</dt>
            <dd className="mt-1 text-sm text-gray-900">
              ${campaign.total_cost_estimate.toFixed(2)}
            </dd>
          </div>
          <div>
            <dt className="text-sm font-medium text-gray-500">Assets Generated</dt>
            <dd className="mt-1 text-sm text-gray-900">
              {campaign.generated_assets?.length || 0}
            </dd>
          </div>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Campaign Details</h3>
          
          <div className="space-y-4">
            <div>
              <dt className="text-sm font-medium text-gray-500">Message</dt>
              <dd className="mt-1 text-sm text-gray-900">{campaign.brief.campaign_message}</dd>
            </div>
            
            <div>
              <dt className="text-sm font-medium text-gray-500">Target Region</dt>
              <dd className="mt-1 text-sm text-gray-900">{campaign.brief.target_region}</dd>
            </div>
            
            <div>
              <dt className="text-sm font-medium text-gray-500">Target Audience</dt>
              <dd className="mt-1 text-sm text-gray-900">
                <div>Age: {campaign.brief.target_audience.age_range}</div>
                {campaign.brief.target_audience.gender && (
                  <div>Gender: {campaign.brief.target_audience.gender}</div>
                )}
                {campaign.brief.target_audience.location && (
                  <div>Location: {campaign.brief.target_audience.location}</div>
                )}
                {campaign.brief.target_audience.interests?.length > 0 && (
                  <div>Interests: {campaign.brief.target_audience.interests.join(', ')}</div>
                )}
              </dd>
            </div>
            
            <div>
              <dt className="text-sm font-medium text-gray-500">Aspect Ratios</dt>
              <dd className="mt-1">
                <div className="flex flex-wrap gap-1">
                  {campaign.brief.aspect_ratios.map(ratio => (
                    <span key={ratio} className="badge-info">
                      {ratio}
                    </span>
                  ))}
                </div>
              </dd>
            </div>
            
            <div>
              <dt className="text-sm font-medium text-gray-500">Language</dt>
              <dd className="mt-1 text-sm text-gray-900">{campaign.brief.language}</dd>
            </div>
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">
            Products ({campaign.brief.products.length})
          </h3>
          
          <div className="space-y-3">
            {campaign.brief.products.map((product, index) => (
              <div key={index} className="border border-gray-200 rounded-lg p-3">
                <div className="flex justify-between items-start">
                  <div>
                    <h4 className="font-medium text-gray-900">{product.name}</h4>
                    <p className="text-sm text-gray-500">{product.category}</p>
                    {product.description && (
                      <p className="text-xs text-gray-600 mt-1">{product.description}</p>
                    )}
                  </div>
                  {product.price && (
                    <div className="text-sm font-medium text-gray-900">
                      ${product.price} {product.currency}
                    </div>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h3 className="text-lg font-medium text-gray-900">Generated Assets</h3>
          {campaign.generated_assets?.length > 0 && (
            <button className="btn-secondary inline-flex items-center">
              <DocumentArrowDownIcon className="h-4 w-4 mr-2" />
              Download All
            </button>
          )}
        </div>

        {assetsLoading ? (
          <div className="flex justify-center py-8">
            <LoadingSpinner />
          </div>
        ) : campaign.generated_assets?.length === 0 ? (
          <div className="text-center py-8 text-gray-500">
            {campaign.status === 'processing' 
              ? 'Assets are being generated...'
              : 'No assets generated yet'
            }
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {campaign.generated_assets.map((asset, index) => (
              <div key={index} className="border border-gray-200 rounded-lg p-4">
                <div className="aspect-w-16 aspect-h-9 bg-gray-100 rounded-lg mb-3">
                  <div className="flex items-center justify-center text-gray-400">
                    <DocumentArrowDownIcon className="h-12 w-12" />
                  </div>
                </div>
                
                <div className="space-y-2">
                  <div className="flex justify-between items-start">
                    <div>
                      <h4 className="text-sm font-medium text-gray-900">
                        {asset.asset.product_name} - {asset.asset.aspect_ratio}
                      </h4>
                      <p className="text-xs text-gray-500">
                        {asset.asset.filename}
                      </p>
                    </div>
                    <span className="text-xs text-gray-500">
                      {(asset.asset.file_size / 1024).toFixed(0)}KB
                    </span>
                  </div>
                  
                  {asset.compliance_checks?.length > 0 && (
                    <div className="flex items-center space-x-2">
                      <span className="text-xs text-gray-500">Compliance:</span>
                      <span className={`text-xs px-2 py-1 rounded ${
                        getComplianceScore(asset.compliance_checks) >= 80
                          ? 'bg-green-100 text-green-800'
                          : getComplianceScore(asset.compliance_checks) >= 60
                          ? 'bg-yellow-100 text-yellow-800'
                          : 'bg-red-100 text-red-800'
                      }`}>
                        {getComplianceScore(asset.compliance_checks)}%
                      </span>
                    </div>
                  )}
                  
                  <div className="flex justify-between items-center pt-2">
                    <span className="text-xs text-gray-500">
                      Generated in {asset.generation_time.toFixed(1)}s
                    </span>
                    <button className="text-blue-600 hover:text-blue-800 text-sm" onClick={() => getAsset(campaign.campaign_id, asset.asset.file_path)}>
                      Retrieve and Open
                    </button>
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {campaign.compliance_summary && Object.keys(campaign.compliance_summary).length > 0 && (
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Compliance Summary</h3>
          
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-2xl font-bold text-gray-900">
                {Math.round(campaign.compliance_summary.overall_score * 100)}%
              </div>
              <div className="text-sm text-gray-500">Overall Score</div>
            </div>
            
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-2xl font-bold text-gray-900">
                {campaign.compliance_summary.total_assets || 0}
              </div>
              <div className="text-sm text-gray-500">Assets Checked</div>
            </div>
            
            <div className="text-center p-4 bg-gray-50 rounded-lg">
              <div className="text-2xl font-bold text-gray-900">
                {campaign.compliance_summary.total_checks || 0}
              </div>
              <div className="text-sm text-gray-500">Total Checks</div>
            </div>
          </div>
          
          {campaign.compliance_summary.average_scores && (
            <div className="mt-4 space-y-2">
              {Object.entries(campaign.compliance_summary.average_scores).map(([type, score]) => (
                <div key={type} className="flex justify-between items-center">
                  <span className="text-sm font-medium text-gray-700 capitalize">
                    {type.replace('_', ' ')} Score
                  </span>
                  <div className="flex items-center space-x-2">
                    <div className="w-32 bg-gray-200 rounded-full h-2">
                      <div 
                        className={`h-2 rounded-full ${
                          score >= 0.8 ? 'bg-green-600' :
                          score >= 0.6 ? 'bg-yellow-600' : 'bg-red-600'
                        }`}
                        style={{ width: `${score * 100}%` }}
                      />
                    </div>
                    <span className="text-sm text-gray-600 min-w-[3rem]">
                      {Math.round(score * 100)}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
