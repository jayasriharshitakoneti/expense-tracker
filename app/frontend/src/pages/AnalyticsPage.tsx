import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import axios from 'axios';
import { 
  ArrowTrendingUpIcon,
  ArrowTrendingDownIcon,
  CalendarIcon,
  ChartBarIcon,
  ChartPieIcon,
  CurrencyDollarIcon,
  DocumentArrowDownIcon
} from '@heroicons/react/24/outline';
import { Dialog, Transition } from '@headlessui/react';
import { Fragment } from 'react';

interface AnalyticsData {
  income_by_category: { category: string; amount: number }[];
  expenses_by_category: { category: string; amount: number }[];
  income_vs_expense: { period: string; income: number; expenses: number }[];
  monthly_trend: { month: string; income: number; expenses: number }[];
  account_balances: { account: string; balance: number }[];
}

const AnalyticsPage = () => {
  const [dateRange, setDateRange] = useState({
    start_date: new Date(new Date().getFullYear(), new Date().getMonth(), 1).toISOString().split('T')[0],
    end_date: new Date().toISOString().split('T')[0]
  });
  const [showExportModal, setShowExportModal] = useState(false);
  const [exportFormat, setExportFormat] = useState('csv');

  // Fetch analytics data
  const { data: analyticsData, isLoading } = useQuery<AnalyticsData>({
    queryKey: ['analytics', dateRange],
    queryFn: async () => {
      const params = new URLSearchParams({
        start_date: dateRange.start_date,
        end_date: dateRange.end_date
      });
      const response = await axios.get(`/api/analytics?${params}`);
      return response.data;
    },
  });

  const handleDateRangeChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setDateRange({
      ...dateRange,
      [e.target.name]: e.target.value
    });
  };

  const handleExport = () => {
    const params = new URLSearchParams({
      start_date: dateRange.start_date,
      end_date: dateRange.end_date,
      format: exportFormat
    });
    
    window.open(`/api/analytics/export?${params}`, '_blank');
    setShowExportModal(false);
  };

  // Calculate total income and expenses
  const totalIncome = analyticsData?.income_vs_expense.reduce((sum, item) => sum + item.income, 0) || 0;
  const totalExpenses = analyticsData?.income_vs_expense.reduce((sum, item) => sum + item.expenses, 0) || 0;
  const netIncome = totalIncome - totalExpenses;

  // Find top spending categories
  const topSpendingCategories = analyticsData?.expenses_by_category
    .sort((a, b) => b.amount - a.amount)
    .slice(0, 5) || [];

  // Find top income categories
  const topIncomeCategories = analyticsData?.income_by_category
    .sort((a, b) => b.amount - a.amount)
    .slice(0, 5) || [];

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h1 className="text-2xl font-bold text-gray-900">Analytics</h1>
        <button
          onClick={() => setShowExportModal(true)}
          className="inline-flex items-center px-4 py-2 border border-gray-300 shadow-sm text-sm font-medium rounded-md text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        >
          <DocumentArrowDownIcon className="-ml-1 mr-2 h-5 w-5" />
          Export
        </button>
      </div>

      {/* Date Range Selector */}
      <div className="bg-white shadow rounded-lg p-4">
        <div className="flex items-center space-x-4">
          <CalendarIcon className="h-5 w-5 text-gray-400" />
          <div className="flex items-center space-x-2">
            <label htmlFor="start_date" className="text-sm font-medium text-gray-700">
              From:
            </label>
            <input
              type="date"
              id="start_date"
              name="start_date"
              className="border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              value={dateRange.start_date}
              onChange={handleDateRangeChange}
            />
          </div>
          <div className="flex items-center space-x-2">
            <label htmlFor="end_date" className="text-sm font-medium text-gray-700">
              To:
            </label>
            <input
              type="date"
              id="end_date"
              name="end_date"
              className="border border-gray-300 rounded-md shadow-sm py-2 px-3 focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              value={dateRange.end_date}
              onChange={handleDateRangeChange}
            />
          </div>
        </div>
      </div>

      {/* Summary Cards */}
      <div className="grid grid-cols-1 gap-5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0 bg-green-100 rounded-md p-3">
                <ArrowTrendingUpIcon className="h-6 w-6 text-green-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Total Income</dt>
                  <dd className="flex items-baseline">
                    <div className="text-2xl font-semibold text-gray-900">
                      ${totalIncome.toFixed(2)}
                    </div>
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0 bg-red-100 rounded-md p-3">
                <ArrowTrendingDownIcon className="h-6 w-6 text-red-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Total Expenses</dt>
                  <dd className="flex items-baseline">
                    <div className="text-2xl font-semibold text-gray-900">
                      ${totalExpenses.toFixed(2)}
                    </div>
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0 bg-blue-100 rounded-md p-3">
                <CurrencyDollarIcon className="h-6 w-6 text-blue-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Net Income</dt>
                  <dd className={`flex items-baseline ${
                    netIncome >= 0 ? 'text-green-600' : 'text-red-600'
                  }`}>
                    <div className="text-2xl font-semibold">
                      {netIncome >= 0 ? '+' : ''}${netIncome.toFixed(2)}
                    </div>
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>

        <div className="bg-white overflow-hidden shadow rounded-lg">
          <div className="p-5">
            <div className="flex items-center">
              <div className="flex-shrink-0 bg-purple-100 rounded-md p-3">
                <ChartBarIcon className="h-6 w-6 text-purple-600" />
              </div>
              <div className="ml-5 w-0 flex-1">
                <dl>
                  <dt className="text-sm font-medium text-gray-500 truncate">Savings Rate</dt>
                  <dd className="flex items-baseline">
                    <div className="text-2xl font-semibold text-gray-900">
                      {totalIncome > 0 ? ((netIncome / totalIncome) * 100).toFixed(1) : '0'}%
                    </div>
                  </dd>
                </dl>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Charts */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Income vs Expenses Chart */}
        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-gray-900">Income vs Expenses</h3>
            <ChartBarIcon className="h-5 w-5 text-gray-400" />
          </div>
          <div className="h-64">
            {isLoading ? (
              <div className="flex justify-center items-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-500"></div>
              </div>
            ) : (
              <div className="relative h-full">
                {/* This would be a chart in a real implementation */}
                <div className="absolute inset-0 flex flex-col justify-center items-center text-gray-500">
                  <ChartBarIcon className="h-12 w-12 mb-2" />
                  <p>Income vs Expenses Chart</p>
                  <p className="text-sm">Would be rendered with a charting library</p>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Expenses by Category Chart */}
        <div className="bg-white shadow rounded-lg p-6">
          <div className="flex items-center justify-between mb-4">
            <h3 className="text-lg font-medium text-gray-900">Expenses by Category</h3>
            <ChartPieIcon className="h-5 w-5 text-gray-400" />
          </div>
          <div className="h-64">
            {isLoading ? (
              <div className="flex justify-center items-center h-full">
                <div className="animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-blue-500"></div>
              </div>
            ) : (
              <div className="relative h-full">
                {/* This would be a chart in a real implementation */}
                <div className="absolute inset-0 flex flex-col justify-center items-center text-gray-500">
                  <ChartPieIcon className="h-12 w-12 mb-2" />
                  <p>Expenses by Category Chart</p>
                  <p className="text-sm">Would be rendered with a charting library</p>
                </div>
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Top Categories */}
      <div className="grid grid-cols-1 gap-5 lg:grid-cols-2">
        {/* Top Spending Categories */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Top Spending Categories</h3>
          <div className="space-y-4">
            {isLoading ? (
              Array(5).fill(0).map((_, i) => (
                <div key={i} className="animate-pulse">
                  <div className="flex justify-between mb-1">
                    <div className="h-4 bg-gray-200 rounded w-1/3"></div>
                    <div className="h-4 bg-gray-200 rounded w-1/4"></div>
                  </div>
                  <div className="h-2 bg-gray-200 rounded w-full"></div>
                </div>
              ))
            ) : topSpendingCategories.length > 0 ? (
              topSpendingCategories.map((category, index) => {
                const percentage = (category.amount / totalExpenses) * 100;
                return (
                  <div key={index}>
                    <div className="flex justify-between text-sm">
                      <span className="font-medium text-gray-900">{category.category}</span>
                      <span className="text-gray-500">${category.amount.toFixed(2)}</span>
                    </div>
                    <div className="mt-1 w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="h-2 rounded-full bg-red-500"
                        style={{ width: `${percentage}%` }}
                      ></div>
                    </div>
                    <div className="mt-1 text-xs text-gray-500">
                      {percentage.toFixed(1)}% of total expenses
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="text-center py-4 text-gray-500">
                No expense data available
              </div>
            )}
          </div>
        </div>

        {/* Top Income Categories */}
        <div className="bg-white shadow rounded-lg p-6">
          <h3 className="text-lg font-medium text-gray-900 mb-4">Top Income Categories</h3>
          <div className="space-y-4">
            {isLoading ? (
              Array(5).fill(0).map((_, i) => (
                <div key={i} className="animate-pulse">
                  <div className="flex justify-between mb-1">
                    <div className="h-4 bg-gray-200 rounded w-1/3"></div>
                    <div className="h-4 bg-gray-200 rounded w-1/4"></div>
                  </div>
                  <div className="h-2 bg-gray-200 rounded w-full"></div>
                </div>
              ))
            ) : topIncomeCategories.length > 0 ? (
              topIncomeCategories.map((category, index) => {
                const percentage = (category.amount / totalIncome) * 100;
                return (
                  <div key={index}>
                    <div className="flex justify-between text-sm">
                      <span className="font-medium text-gray-900">{category.category}</span>
                      <span className="text-gray-500">${category.amount.toFixed(2)}</span>
                    </div>
                    <div className="mt-1 w-full bg-gray-200 rounded-full h-2">
                      <div
                        className="h-2 rounded-full bg-green-500"
                        style={{ width: `${percentage}%` }}
                      ></div>
                    </div>
                    <div className="mt-1 text-xs text-gray-500">
                      {percentage.toFixed(1)}% of total income
                    </div>
                  </div>
                );
              })
            ) : (
              <div className="text-center py-4 text-gray-500">
                No income data available
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Export Modal */}
      <Transition appear show={showExportModal} as={Fragment}>
        <Dialog as="div" className="relative z-10" onClose={() => setShowExportModal(false)}>
          <Transition.Child
            as={Fragment}
            enter="ease-out duration-300"
            enterFrom="opacity-0"
            enterTo="opacity-100"
            leave="ease-in duration-200"
            leaveFrom="opacity-100"
            leaveTo="opacity-0"
          >
            <div className="fixed inset-0 bg-black bg-opacity-25" />
          </Transition.Child>

          <div className="fixed inset-0 overflow-y-auto">
            <div className="flex min-h-full items-center justify-center p-4 text-center">
              <Transition.Child
                as={Fragment}
                enter="ease-out duration-300"
                enterFrom="opacity-0 scale-95"
                enterTo="opacity-100 scale-100"
                leave="ease-in duration-200"
                leaveFrom="opacity-100 scale-100"
                leaveTo="opacity-0 scale-95"
              >
                <Dialog.Panel className="w-full max-w-md transform overflow-hidden rounded-2xl bg-white p-6 text-left align-middle shadow-xl transition-all">
                  <Dialog.Title
                    as="h3"
                    className="text-lg font-medium leading-6 text-gray-900"
                  >
                    Export Analytics Data
                  </Dialog.Title>
                  <div className="mt-4 space-y-4">
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Export Format
                      </label>
                      <div className="grid grid-cols-3 gap-3">
                        <button
                          type="button"
                          className={`px-4 py-2 text-sm font-medium rounded-md ${
                            exportFormat === 'csv'
                              ? 'bg-blue-600 text-white'
                              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                          }`}
                          onClick={() => setExportFormat('csv')}
                        >
                          CSV
                        </button>
                        <button
                          type="button"
                          className={`px-4 py-2 text-sm font-medium rounded-md ${
                            exportFormat === 'json'
                              ? 'bg-blue-600 text-white'
                              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                          }`}
                          onClick={() => setExportFormat('json')}
                        >
                          JSON
                        </button>
                        <button
                          type="button"
                          className={`px-4 py-2 text-sm font-medium rounded-md ${
                            exportFormat === 'pdf'
                              ? 'bg-blue-600 text-white'
                              : 'bg-gray-100 text-gray-700 hover:bg-gray-200'
                          }`}
                          onClick={() => setExportFormat('pdf')}
                        >
                          PDF
                        </button>
                      </div>
                    </div>
                    <div>
                      <label className="block text-sm font-medium text-gray-700 mb-2">
                        Date Range
                      </label>
                      <div className="space-y-2">
                        <div className="flex items-center space-x-2">
                          <label className="text-sm text-gray-500">From:</label>
                          <span className="text-sm font-medium">{dateRange.start_date}</span>
                        </div>
                        <div className="flex items-center space-x-2">
                          <label className="text-sm text-gray-500">To:</label>
                          <span className="text-sm font-medium">{dateRange.end_date}</span>
                        </div>
                      </div>
                    </div>
                  </div>

                  <div className="mt-6 flex justify-end space-x-3">
                    <button
                      type="button"
                      className="inline-flex justify-center rounded-md border border-transparent bg-gray-100 px-4 py-2 text-sm font-medium text-gray-900 hover:bg-gray-200 focus:outline-none focus-visible:ring-2 focus-visible:ring-gray-500 focus-visible:ring-offset-2"
                      onClick={() => setShowExportModal(false)}
                    >
                      Cancel
                    </button>
                    <button
                      type="button"
                      className="inline-flex justify-center rounded-md border border-transparent bg-blue-600 px-4 py-2 text-sm font-medium text-white hover:bg-blue-700 focus:outline-none focus-visible:ring-2 focus-visible:ring-blue-500 focus-visible:ring-offset-2"
                      onClick={handleExport}
                    >
                      Export
                    </button>
                  </div>
                </Dialog.Panel>
              </Transition.Child>
            </div>
          </div>
        </Dialog>
      </Transition>
    </div>
  );
};

export default AnalyticsPage;