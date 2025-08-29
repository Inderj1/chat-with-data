import { X, FileSpreadsheet, FileText, Search } from 'lucide-react'
import { useState, useMemo } from 'react'

interface DataViewerProps {
  data: any[]
  onClose: () => void
}

export function SimpleDataViewer({ data, onClose }: DataViewerProps) {
  const [quickFilter, setQuickFilter] = useState('')
  const [currentPage, setCurrentPage] = useState(0)
  const [rowsPerPage, setRowsPerPage] = useState(25)
  
  // Validate data
  if (!data || !Array.isArray(data) || data.length === 0) {
    return (
      <div className="w-[600px] bg-white border-l border-gray-200 flex flex-col h-full shadow-xl">
        <div className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <h3 className="text-lg font-semibold">No Data Available</h3>
            <button onClick={onClose} className="p-1 hover:bg-gray-100 rounded">
              <X className="h-5 w-5" />
            </button>
          </div>
        </div>
        <div className="flex-1 flex items-center justify-center">
          <p className="text-gray-500">No results to display</p>
        </div>
      </div>
    )
  }
  
  // Get columns from first row
  const columns = useMemo(() => {
    if (!data[0] || typeof data[0] !== 'object') return []
    return Object.keys(data[0])
  }, [data])
  
  // Filter data
  const filteredData = useMemo(() => {
    if (!quickFilter) return data
    
    return data.filter(row => {
      const searchStr = quickFilter.toLowerCase()
      return Object.values(row).some(val => 
        String(val).toLowerCase().includes(searchStr)
      )
    })
  }, [data, quickFilter])
  
  // Paginate data
  const paginatedData = useMemo(() => {
    const start = currentPage * rowsPerPage
    const end = start + rowsPerPage
    return filteredData.slice(start, end)
  }, [filteredData, currentPage, rowsPerPage])
  
  const totalPages = Math.ceil(filteredData.length / rowsPerPage)
  
  const downloadCSV = () => {
    const headers = columns.join(',')
    const csvRows = filteredData.map(row =>
      columns.map(col => JSON.stringify(row[col] ?? '')).join(',')
    )
    const csv = [headers, ...csvRows].join('\n')
    const blob = new Blob([csv], { type: 'text/csv' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `data_export_${new Date().getTime()}.csv`
    a.click()
    URL.revokeObjectURL(url)
  }
  
  const downloadJSON = () => {
    const json = JSON.stringify(filteredData, null, 2)
    const blob = new Blob([json], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `data_export_${new Date().getTime()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }
  
  return (
    <div className="w-[700px] bg-white border-l border-gray-200 flex flex-col h-full shadow-xl">
      {/* Header */}
      <div className="p-4 border-b border-gray-200 bg-gradient-to-r from-blue-50 to-indigo-50">
        <div className="flex items-center justify-between mb-3">
          <h3 className="text-lg font-semibold text-gray-800">Query Results</h3>
          <button
            onClick={onClose}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <X className="h-5 w-5" />
          </button>
        </div>
        
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2 text-sm text-gray-600">
            <span className="px-2 py-1 bg-blue-100 text-blue-700 rounded text-xs">
              {filteredData.length} rows
            </span>
          </div>
          
          <div className="flex items-center gap-2">
            <button
              onClick={downloadCSV}
              className="px-3 py-1 text-xs border border-gray-300 rounded hover:bg-gray-50 flex items-center gap-1"
            >
              <FileSpreadsheet className="h-3 w-3" />
              CSV
            </button>
            <button
              onClick={downloadJSON}
              className="px-3 py-1 text-xs border border-gray-300 rounded hover:bg-gray-50 flex items-center gap-1"
            >
              <FileText className="h-3 w-3" />
              JSON
            </button>
          </div>
        </div>
        
        {/* Quick Filter */}
        <div className="relative">
          <Search className="absolute left-3 top-1/2 transform -translate-y-1/2 h-4 w-4 text-gray-400" />
          <input
            type="text"
            placeholder="Search in results..."
            value={quickFilter}
            onChange={(e) => {
              setQuickFilter(e.target.value)
              setCurrentPage(0)
            }}
            className="w-full pl-9 pr-3 py-2 text-sm border border-gray-300 rounded focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </div>
      </div>
      
      {/* Table */}
      <div className="flex-1 overflow-auto">
        <table className="w-full text-sm">
          <thead className="bg-gray-50 sticky top-0">
            <tr>
              {columns.map(col => (
                <th key={col} className="px-3 py-2 text-left font-medium text-gray-700 border-b">
                  {col.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase())}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {paginatedData.map((row, idx) => (
              <tr key={idx} className="hover:bg-gray-50 border-b">
                {columns.map(col => (
                  <td key={col} className="px-3 py-2 text-gray-600">
                    {row[col] === null || row[col] === undefined ? (
                      <span className="text-gray-400 italic">null</span>
                    ) : typeof row[col] === 'boolean' ? (
                      <span className={`px-2 py-0.5 rounded text-xs ${
                        row[col] ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-700'
                      }`}>
                        {row[col] ? 'True' : 'False'}
                      </span>
                    ) : typeof row[col] === 'number' ? (
                      <span className="font-mono">{row[col].toLocaleString()}</span>
                    ) : (
                      <span title={String(row[col])} className="truncate block max-w-xs">
                        {String(row[col])}
                      </span>
                    )}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      
      {/* Pagination */}
      <div className="px-4 py-2 border-t border-gray-200 bg-gray-50 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <label className="text-xs text-gray-600">Rows per page:</label>
          <select
            value={rowsPerPage}
            onChange={(e) => {
              setRowsPerPage(Number(e.target.value))
              setCurrentPage(0)
            }}
            className="text-xs border border-gray-300 rounded px-2 py-1"
          >
            <option value={10}>10</option>
            <option value={25}>25</option>
            <option value={50}>50</option>
            <option value={100}>100</option>
          </select>
        </div>
        
        <div className="flex items-center gap-2">
          <button
            onClick={() => setCurrentPage(prev => Math.max(0, prev - 1))}
            disabled={currentPage === 0}
            className="px-2 py-1 text-xs border border-gray-300 rounded hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Previous
          </button>
          <span className="text-xs text-gray-600">
            Page {currentPage + 1} of {totalPages || 1}
          </span>
          <button
            onClick={() => setCurrentPage(prev => Math.min(totalPages - 1, prev + 1))}
            disabled={currentPage >= totalPages - 1}
            className="px-2 py-1 text-xs border border-gray-300 rounded hover:bg-gray-100 disabled:opacity-50 disabled:cursor-not-allowed"
          >
            Next
          </button>
        </div>
      </div>
    </div>
  )
}