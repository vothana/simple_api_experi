# Thread Pool Settings - Complete Guide

## What is a Thread Pool?

A **thread pool** is a collection of worker threads that are created once and reused to execute multiple tasks concurrently. Instead of creating a new thread for each task (which is expensive), a thread pool maintains a fixed number of threads that can handle multiple tasks efficiently.

### In This Application

The API Tester uses Python's `ThreadPoolExecutor` to run multiple API requests concurrently:
- **User Creation**: Create multiple users simultaneously
- **User Login**: Login multiple users at the same time
- **API Testing**: Test APIs with multiple users concurrently

## How Thread Pools Work Here

### 1. **Thread Pool Size**
- **Setting Location**: Config Panel → "Thread Pool Size" (spinbox, 1-100)
- **Default Value**: 10 threads
- **What it means**: Maximum number of API requests that can run at the same time

### Example:
```
Thread Pool Size = 10
100 users to login

Result:
- 10 users login simultaneously (first batch)
- When one finishes, another starts
- Continues until all 100 users are processed
- Much faster than doing one at a time!
```

### 2. **Where It's Used**

```python
# User Creation Tab
ThreadPoolExecutor(max_workers=10)  # Creates 10 threads
→ 10 user registrations happen at once

# Login Tab
ThreadPoolExecutor(max_workers=10)  # Creates 10 threads
→ 10 login requests happen at once

# API Testing Tab
ThreadPoolExecutor(max_workers=10)  # Creates 10 threads
→ 10 API test requests happen at once
```

## Thread Pool Size Guidelines

### **Too Low (e.g., 1-2 threads)**
- ✅ Safe for system resources
- ❌ Very slow - processes one request at a time
- ❌ Not utilizing your system's capabilities

### **Optimal (e.g., 10-20 threads)**
- ✅ Good balance of speed and resource usage
- ✅ Most systems can handle this comfortably
- ✅ Recommended for most use cases

### **Too High (e.g., 50-100 threads)**
- ✅ Very fast processing
- ⚠️ High CPU usage
- ⚠️ High memory usage (~10MB per thread)
- ⚠️ May overwhelm the API server
- ⚠️ May cause system slowdown

## Auto-Suggest Feature

The application includes an **"Auto Suggest"** button that calculates the optimal thread pool size based on:

### Factors Considered:
1. **CPU Cores**: `suggested = cpu_count * 2`
   - Example: 8 CPU cores → suggests 16 threads

2. **Available Memory**: `max_by_memory = (available_GB * 1024) / 10`
   - Assumes ~10MB per thread
   - Example: 4GB available → max 400 threads (but capped at 100)

3. **System Load**: Checks current CPU and memory usage

### How to Use:
1. Click **"Auto Suggest"** button in Config Panel
2. The spinbox will update to the suggested value
3. Review any warnings shown
4. Adjust if needed based on your specific requirements

## Resource Monitoring & Warnings

The application monitors system resources and shows warnings:

### Warning Levels:

#### **Info/Warning (Orange)**
- Thread pool size is high compared to CPU cores
- Example: "Thread pool size (50) is very high compared to CPU cores (8)"
- **Action**: Usually safe, but monitor system performance

#### **Critical (Red)**
- Insufficient memory for the thread pool size
- Example: "Insufficient memory for 100 threads - only 500MB available"
- **Action**: **Reduce thread pool size** before running operations

### Real-Time Monitoring:
- **CPU Usage**: Shown in "System Resources" panel
- **Memory Usage**: Shown in "System Resources" panel
- **Warnings**: Automatically displayed when thresholds are exceeded

## Best Practices

### 1. **Start Conservative**
- Begin with 5-10 threads
- Monitor system resources
- Gradually increase if needed

### 2. **Consider Your API Server**
- Don't overwhelm the API with too many concurrent requests
- Some APIs have rate limits
- Start with 10-20 threads for API testing

### 3. **Monitor System Resources**
- Watch CPU and memory usage in the Config Panel
- If system becomes slow, reduce thread pool size
- Use "Auto Suggest" as a starting point

### 4. **Different Use Cases**

| Use Case | Recommended Threads | Reason |
|----------|-------------------|---------|
| User Creation | 10-20 | Usually fast, safe to parallelize |
| User Login | 10-15 | May involve token validation, moderate load |
| API Testing | 5-15 | Depends on API server capacity |
| Heavy API Load | 20-50 | Only if server can handle it |

## Technical Details

### Memory Usage
- **Estimated**: ~10MB per thread
- **Calculation**: `thread_pool_size * 10MB`
- Example: 50 threads ≈ 500MB memory

### CPU Usage
- Each thread can use CPU time
- More threads = more CPU usage
- Optimal: `CPU_cores * 2` threads (for I/O-bound tasks like API calls)

### Thread Lifecycle
```
1. Thread Pool Created (e.g., 10 threads)
2. Tasks Submitted (e.g., 100 API requests)
3. Threads Execute Tasks Concurrently
4. When Thread Finishes → Picks Next Task
5. All Tasks Complete → Thread Pool Closes
```

## Configuration

### Settings Location
- **Config Panel** (right side of main window)
- **Thread Pool Size** group box
- Spinbox: 1-100 range
- **Auto Suggest** button

### Persistence
- Thread pool size is **saved automatically** when changed
- Stored in encrypted configuration file
- Loaded on application startup

## Troubleshooting

### Problem: "System is slow when running tests"
- **Solution**: Reduce thread pool size (try 5-10)

### Problem: "Tests are taking too long"
- **Solution**: Increase thread pool size (try 20-30)
- **But**: Monitor system resources first!

### Problem: "Memory warning appears"
- **Solution**: Reduce thread pool size
- **Check**: Available memory in System Resources panel

### Problem: "API server is rejecting requests"
- **Solution**: Reduce thread pool size (may be rate limiting)
- **Check**: API server logs for rate limit errors

## Example Scenarios

### Scenario 1: Creating 100 Users
```
Thread Pool Size: 10
Time per request: ~500ms
Total time: ~5 seconds (instead of 50 seconds sequentially)
```

### Scenario 2: Logging in 50 Users
```
Thread Pool Size: 10
Time per request: ~1 second
Total time: ~5 seconds (instead of 50 seconds sequentially)
```

### Scenario 3: Testing API with 200 Users
```
Thread Pool Size: 20
Time per request: ~200ms
Total time: ~2 seconds (instead of 40 seconds sequentially)
```

## Summary

- **Thread Pool Size** = Number of concurrent operations
- **Default**: 10 (good starting point)
- **Range**: 1-100 (adjustable in Config Panel)
- **Auto Suggest**: Calculates optimal size based on system
- **Monitoring**: Real-time CPU/memory tracking with warnings
- **Best Practice**: Start conservative, monitor, adjust as needed

---

**Remember**: More threads = faster processing, but also more system resource usage. Find the balance that works best for your system and API server!

