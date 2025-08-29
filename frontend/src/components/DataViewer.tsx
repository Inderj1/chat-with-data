import { X, FileSpreadsheet, FileText, Search } from 'lucide-react'
import { useState, useMemo, useEffect } from 'react'
import { DataGrid, GridColDef } from '@mui/x-data-grid'
import { ThemeProvider, createTheme } from '@mui/material/styles'
import { Box, IconButton, Typography, Button, Paper, Chip, TextField } from '@mui/material'

interface DataViewerProps {
  data: any[]
  onClose: () => void
}

const theme = createTheme({
  palette: {
    primary: {
      main: '#3b82f6',
    },
    secondary: {
      main: '#64748b',
    },
  },
})

export function DataViewer({ data, onClose }: DataViewerProps) {
  const [selectionModel, setSelectionModel] = useState<any[]>([])
  const [quickFilter, setQuickFilter] = useState('')
  const [hasError, setHasError] = useState(false)
  
  useEffect(() => {
    console.log('DataViewer received data:', data)
    setHasError(false)
  }, [data])
  
  // Better validation of data
  if (!data || !Array.isArray(data) || data.length === 0) {
    return (
      <Paper className="w-[600px] bg-white border-l border-gray-200 flex flex-col h-full shadow-xl">
        <Box className="p-4 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <Typography variant="h6">No Data Available</Typography>
            <IconButton onClick={onClose} size="small">
              <X className="h-5 w-5" />
            </IconButton>
          </div>
        </Box>
        <Box className="flex-1 flex items-center justify-center">
          <Typography color="textSecondary">No results to display</Typography>
        </Box>
      </Paper>
    )
  }
  
  // Generate columns from data
  const columns: GridColDef[] = useMemo(() => {
    if (!data || !Array.isArray(data) || data.length === 0 || !data[0]) return []
    
    // Ensure we have valid object data
    const firstRow = data[0]
    if (typeof firstRow !== 'object' || firstRow === null) return []
    
    return Object.keys(firstRow).map(key => ({
      field: key,
      headerName: key.replace(/_/g, ' ').replace(/\b\w/g, l => l.toUpperCase()),
      flex: 1,
      minWidth: 100,
      sortable: true,
      filterable: true,
      resizable: true,
      renderCell: (params) => {
        const value = params.value
        
        // Special rendering for different data types
        if (value === null || value === undefined) {
          return <span className="text-gray-400 italic">null</span>
        }
        if (typeof value === 'boolean') {
          return (
            <Chip 
              label={value ? 'True' : 'False'} 
              size="small" 
              color={value ? 'success' : 'default'}
              variant="outlined"
            />
          )
        }
        if (typeof value === 'number') {
          return <span className="font-mono">{value.toLocaleString()}</span>
        }
        if (value instanceof Date) {
          return <span>{new Date(value).toLocaleString()}</span>
        }
        
        return <span title={String(value)}>{String(value)}</span>
      }
    }))
  }, [data])

  // Add id field to rows if not present and filter
  const rows = useMemo(() => {
    if (!data || !Array.isArray(data) || data.length === 0) return []
    
    const processedData = data.map((row, index) => ({
      id: row?.id ?? index,
      ...row
    }))
    
    if (!quickFilter) return processedData
    
    return processedData.filter(row => {
      const searchStr = quickFilter.toLowerCase()
      return Object.values(row).some(val => 
        String(val).toLowerCase().includes(searchStr)
      )
    })
  }, [data, quickFilter])

  const downloadCSV = () => {
    const selectedRows = selectionModel.length > 0 
      ? rows.filter(row => selectionModel.includes(row.id))
      : rows
      
    const headers = Object.keys(data[0]).join(',')
    const csvRows = selectedRows.map(row =>
      Object.keys(data[0]).map(col => JSON.stringify(row[col] ?? '')).join(',')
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
    const selectedRows = selectionModel.length > 0 
      ? rows.filter(row => selectionModel.includes(row.id))
      : rows
      
    const json = JSON.stringify(selectedRows, null, 2)
    const blob = new Blob([json], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `data_export_${new Date().getTime()}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <ThemeProvider theme={theme}>
      <Paper className="w-[600px] bg-white border-l border-gray-200 flex flex-col h-full shadow-xl">
        {/* Header */}
        <Box className="p-4 border-b border-gray-200 bg-gradient-to-r from-blue-50 to-indigo-50">
          <div className="flex items-center justify-between mb-3">
            <Typography variant="h6" className="font-semibold text-gray-800">
              Query Results
            </Typography>
            <IconButton
              onClick={onClose}
              size="small"
              className="hover:bg-gray-200"
            >
              <X className="h-5 w-5" />
            </IconButton>
          </div>
          
          <div className="flex items-center justify-between mb-3">
            <div className="flex items-center gap-2 text-sm text-gray-600">
              <Chip 
                label={`${rows.length} rows`} 
                size="small" 
                color="primary" 
                variant="outlined"
              />
              {selectionModel.length > 0 && (
                <Chip 
                  label={`${selectionModel.length} selected`} 
                  size="small" 
                  color="secondary"
                />
              )}
            </div>
            
            <div className="flex items-center gap-2">
              <Button
                onClick={downloadCSV}
                startIcon={<FileSpreadsheet className="h-4 w-4" />}
                size="small"
                variant="outlined"
                className="normal-case text-xs"
              >
                CSV
              </Button>
              <Button
                onClick={downloadJSON}
                startIcon={<FileText className="h-4 w-4" />}
                size="small"
                variant="outlined"
                className="normal-case text-xs"
              >
                JSON
              </Button>
            </div>
          </div>
          
          {/* Quick Filter */}
          <TextField
            size="small"
            variant="outlined"
            placeholder="Search in results..."
            value={quickFilter}
            onChange={(e) => setQuickFilter(e.target.value)}
            InputProps={{
              startAdornment: <Search className="h-4 w-4 mr-2 text-gray-400" />,
            }}
            fullWidth
            className="bg-white"
          />
        </Box>
        
        {/* DataGrid */}
        <Box className="flex-1 p-4 bg-gray-50">
          {rows.length > 0 && columns.length > 0 ? (
          <DataGrid
            rows={rows}
            columns={columns}
            checkboxSelection
            disableRowSelectionOnClick
            onRowSelectionModelChange={(newSelection: any) => {
              setSelectionModel(Array.isArray(newSelection) ? newSelection : [])
            }}
            rowSelectionModel={selectionModel}
            initialState={{
              pagination: {
                paginationModel: { 
                  pageSize: 25,
                  page: 0 
                },
              },
            }}
            pageSizeOptions={[10, 25, 50, 100]}
            density="compact"
            autoHeight={false}
            disableColumnFilter={false}
            disableColumnSelector={false}
            disableDensitySelector={false}
            sx={{
              border: 'none',
              backgroundColor: 'white',
              borderRadius: '8px',
              '& .MuiDataGrid-cell': {
                borderBottom: '1px solid #f1f5f9',
                fontSize: '0.875rem',
              },
              '& .MuiDataGrid-columnHeaders': {
                backgroundColor: '#f8fafc',
                borderBottom: '2px solid #e2e8f0',
                fontSize: '0.875rem',
                fontWeight: 600,
              },
              '& .MuiDataGrid-footerContainer': {
                borderTop: '2px solid #e2e8f0',
                backgroundColor: '#f8fafc',
              },
              '& .MuiDataGrid-row:hover': {
                backgroundColor: '#f8fafc',
              },
              '& .MuiDataGrid-row.Mui-selected': {
                backgroundColor: '#eff6ff',
                '&:hover': {
                  backgroundColor: '#dbeafe',
                },
              },
              '& .MuiDataGrid-cell:focus': {
                outline: 'none',
              },
              '& .MuiDataGrid-columnHeader:focus': {
                outline: 'none',
              },
              '& .MuiCheckbox-root': {
                color: '#94a3b8',
                '&.Mui-checked': {
                  color: '#3b82f6',
                },
              },
            }}
          />
          ) : (
            <Box className="flex-1 flex items-center justify-center">
              <Typography color="textSecondary">No data to display</Typography>
            </Box>
          )}
        </Box>
        
        {/* Status Bar */}
        <Box className="px-4 py-2 border-t border-gray-200 bg-gray-50 text-xs text-gray-600">
          <div className="flex justify-between items-center">
            <span>
              {rows.length > 100 
                ? `Showing ${Math.min(rows.length, 100)} of ${rows.length} total rows`
                : `${rows.length} total rows`
              }
            </span>
            <span>
              {selectionModel.length > 0 && `${selectionModel.length} rows selected`}
            </span>
          </div>
        </Box>
      </Paper>
    </ThemeProvider>
  )
}