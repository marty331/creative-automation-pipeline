import React from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from 'react-query';
import { 
  PlusIcon, 
  ChartBarIcon, 
  ClockIcon, 
  CheckCircleIcon,
  ExclamationTriangleIcon,
  RectangleStackIcon
} from '@heroicons/react/24/outline';
import { campaignAPI, healthAPI } from '../services/api';
import LoadingSpinner from '../components/LoadingSpinner';

export default function Dashboard() {
  const { data: healthData, isLoading: healthLoading } = useQuery(
    'health',
    healthAPI.getHealth,
    {
      refetchInterval: 30000, // Refetch every 30 seconds
    }
  );

  const { data: campaignData, isLoading: campaignsLoading } = useQuery(
    'campaigns',
    () => campaignAPI.getCampaigns({ limit: 5 }),
    {
      refetchInterval: 10000, // Refetch every 10 seconds
    }
  );

  const { data: monitoringData } = useQuery(
    'monitoring',
    healthAPI.getMonitoring,
    {
      refetchInterval: 30000,
    }
  );

  const campaigns = campaignData?.data || [];
  const systemHealth = healthData?.data || {};
  const monitoring = monitoringData?.data || {};

  const stats = [
    {
      name: 'Total Campaigns',
      value: monitoring.overview?.total_campaigns || campaigns.length,
      icon: RectangleStackIcon,
      color: 'text-blue-600',
      bgColor: 'bg-blue-100',
    },
    {
      name: 'Active Processing',
      value: monitoring.overview?.active_processing || 0,
      icon: ClockIcon,
      color: 'text-yellow-600',
      bgColor: 'bg-yellow-100',
    },
    {
      name: 'Completed Today',
      value: monitoring.overview?.completed_today || 0,
      icon: CheckCircleIcon,
      color: 'text-green-600',
      bgColor: 'bg-green-100',
    },
    {
      name: 'Success Rate',
      value: `${Math.round((monitoring.performance?.success_rate || 1) * 100)}%`,
      icon: ChartBarIcon,
      color: 'text-purple-600',
      bgColor: 'bg-purple-100',
    },
  ];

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

  const getHealthStatus = () => {
    const status = systemHealth.status || 'unknown';
    const statusConfig = {
      healthy: { color: 'text-green-600', bgColor: 'bg-green-100', text: 'Healthy' },
      degraded: { color: 'text-yellow-600', bgColor: 'bg-yellow-100', text: 'Degraded' },
      unhealthy: { color: 'text-red-600', bgColor: 'bg-red-100', text: 'Unhealthy' },
      unknown: { color: 'text-gray-600', bgColor: 'bg-gray-100', text: 'Unknown' },
    };
    
    return statusConfig[status] || statusConfig.unknown;
  };

  const healthStatus = getHealthStatus();

  if (healthLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <LoadingSpinner size="lg" />
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="md:flex md:items-center md:justify-between">
        <div className="min-w-0 flex-1">
          <h1 className="text-2xl font-bold leading-7 text-gray-900 sm:truncate sm:text-3xl">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-gray-500">
            Welcome to your Creative Automation Pipeline
          </p>
        </div>
        <div className="mt-4 flex md:ml-4 md:mt-0">
          <Link
            to="/campaigns/new"
            className="btn-primary inline-flex items-center"
          >
            <PlusIcon className="-ml-1 mr-2 h-5 w-5" />
            New Campaign
          </Link>
        </div>
      </div>

      {systemHealth.status && systemHealth.status !== 'healthy' && (
        <div className="rounded-md bg-yellow-50 p-4">
          <div className="flex">
            <ExclamationTriangleIcon className="h-5 w-5 text-yellow-400" />
            <div className="ml-3">
              <h3 className="text-sm font-medium text-yellow-800">
                System Status: {healthStatus.text}
              </h3>
              <div className="mt-2 text-sm text-yellow-700">
                <p>Some services may be experiencing issues. Check the settings page for details.</p>
              </div>
            </div>
          </div>
        </div>
      )}

      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <div key={stat.name} className="card">
            <div className="flex items-center">
              <div className={`flex-shrink-0 rounded-md p-3 ${stat.bgColor}`}>
                <stat.icon className={`h-6 w-6 ${stat.color}`} />
              </div>
              <div className="ml-4">
                <dt className="text-sm font-medium text-gray-500 truncate">
                  {stat.name}
                </dt>
                <dd className="text-2xl font-bold text-gray-900">{stat.value}</dd>
              </div>
            </div>
          </div>
        ))}
      </div>

      <div className="card">
        <div className="flex items-center justify-between mb-6">
          <h2 className="text-lg font-semibold text-gray-900">Recent Campaigns</h2>
          <Link
            to="/campaigns"
            className="text-sm text-blue-600 hover:text-blue-500 font-medium"
          >
            View all
          </Link>
        </div>

        {campaignsLoading ? (
          <div className="flex justify-center py-8">
            <LoadingSpinner />
          </div>
        ) : campaigns.length === 0 ? (
          <div className="text-center py-12">
            <RectangleStackIcon className="mx-auto h-12 w-12 text-gray-400" />
            <h3 className="mt-2 text-sm font-medium text-gray-900">No campaigns</h3>
            <p className="mt-1 text-sm text-gray-500">Get started by creating a new campaign.</p>
            <div className="mt-6">
              <Link to="/campaigns/new" className="btn-primary">
                New Campaign
              </Link>
            </div>
          </div>
        ) : (
          <div className="overflow-hidden">
            <table className="min-w-full divide-y divide-gray-200">
              <thead>
                <tr>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Campaign
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Status
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Products
                  </th>
                  <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">
                    Created
                  </th>
                  <th className="relative px-6 py-3">
                    <span className="sr-only">Actions</span>
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-200">
                {campaigns.map((campaign, index) => (
                  <tr key={`${campaign.campaign_id}-${index}`} className="hover:bg-gray-50">
                    <td className="px-6 py-4 whitespace-nowrap">
                      <div>
                        <div className="text-sm font-medium text-gray-900">
                          {campaign.brief?.campaign_message?.slice(0, 50)}...
                        </div>
                        <div className="text-sm text-gray-500">
                          {campaign.brief?.target_region}
                        </div>
                      </div>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap">
                      {getStatusBadge(campaign.status)}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {campaign.brief?.products?.length || 0} products
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
                      {new Date(campaign.created_at).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-right text-sm font-medium">
                      <Link
                        to={`/campaigns/${campaign.campaign_id}`}
                        className="text-blue-600 hover:text-blue-900"
                      >
                        View
                      </Link>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">System Health</h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Overall Status</span>
              <span className={`inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium ${healthStatus.bgColor} ${healthStatus.color}`}>
                {healthStatus.text}
              </span>
            </div>
            {systemHealth.services && Object.entries(systemHealth.services).map(([service, status]) => (
              <div key={service} className="flex items-center justify-between">
                <span className="text-sm text-gray-500 capitalize">
                  {service.replace('_', ' ')}
                </span>
                <span className={`text-xs px-2 py-1 rounded ${
                  status === 'healthy' || status === 'configured' 
                    ? 'bg-green-100 text-green-800' 
                    : status === 'degraded' 
                    ? 'bg-yellow-100 text-yellow-800'
                    : 'bg-red-100 text-red-800'
                }`}>
                  {status}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="card">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Performance</h3>
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Avg. Processing Time</span>
              <span className="text-sm font-medium text-gray-900">
                {monitoring.overview?.avg_processing_time_seconds || 0}s
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Success Rate</span>
              <span className="text-sm font-medium text-gray-900">
                {Math.round((monitoring.performance?.success_rate || 1) * 100)}%
              </span>
            </div>
            <div className="flex items-center justify-between">
              <span className="text-sm text-gray-500">Campaigns (24h)</span>
              <span className="text-sm font-medium text-gray-900">
                {monitoring.performance?.campaigns_last_24h || 0}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
