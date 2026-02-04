"""
Forecast Service
Predicts future expenses using Prophet or simple ML model
"""
import pandas as pd
import numpy as np
from typing import List, Dict, Any, Optional
from datetime import datetime, timedelta

try:
    from prophet import Prophet
    PROPHET_AVAILABLE = True
except ImportError:
    PROPHET_AVAILABLE = False
    print("Warning: Prophet not available. Using simple forecasting method.")

class ForecastService:
    def __init__(self):
        """Initialize Forecast Service"""
        self.prophet_available = PROPHET_AVAILABLE
    
    def forecast_expenses(self, expenses: List[Dict[str, Any]], months: int = 3) -> Dict[str, Any]:
        """
        Forecast expenses for next N months
        
        Args:
            expenses: List of expense dictionaries with 'date' and 'amount'
            months: Number of months to forecast (default: 3)
            
        Returns:
            Dictionary with forecasted expenses by month
        """
        if not expenses or len(expenses) < 3:
            return self._get_default_forecast(months)
        
        try:
            # Prepare data
            df = self._prepare_dataframe(expenses)
            
            if len(df) < 7:  # Need at least 7 data points
                return self._simple_forecast(df, months)
            
            if self.prophet_available:
                return self._prophet_forecast(df, months)
            else:
                return self._simple_forecast(df, months)
                
        except Exception as e:
            print(f"Error forecasting expenses: {e}")
            return self._get_default_forecast(months)
    
    def _prepare_dataframe(self, expenses: List[Dict[str, Any]]) -> pd.DataFrame:
        """Prepare dataframe from expenses"""
        data = []
        for exp in expenses:
            date_str = exp.get('date', '')
            amount = exp.get('amount', 0)
            
            if date_str and amount:
                try:
                    # Parse date
                    if len(date_str) >= 10:
                        date_obj = datetime.strptime(date_str[:10], '%Y-%m-%d')
                    else:
                        continue
                    
                    data.append({
                        'ds': date_obj,
                        'y': float(amount)
                    })
                except:
                    continue
        
        if not data:
            return pd.DataFrame()
        
        df = pd.DataFrame(data)
        df = df.sort_values('ds')
        
        # Aggregate by day
        df = df.groupby('ds')['y'].sum().reset_index()
        
        return df
    
    def _prophet_forecast(self, df: pd.DataFrame, months: int) -> Dict[str, Any]:
        """Forecast using Prophet"""
        try:
            model = Prophet(
                yearly_seasonality=False,
                weekly_seasonality=True,
                daily_seasonality=False
            )
            
            model.fit(df)
            
            # Create future dates
            future = model.make_future_dataframe(periods=months * 30)
            forecast = model.predict(future)
            
            # Get last N months
            forecasted = forecast.tail(months * 30)
            
            # Aggregate by month
            forecasted['month'] = forecasted['ds'].dt.to_period('M')
            monthly_forecast = forecasted.groupby('month').agg({
                'yhat': 'mean',
                'yhat_lower': 'mean',
                'yhat_upper': 'mean'
            }).tail(months)
            
            result = {}
            for month, row in monthly_forecast.iterrows():
                month_str = str(month)
                result[month_str] = {
                    'forecasted': float(row['yhat']),
                    'lower': float(row['yhat_lower']),
                    'upper': float(row['yhat_upper'])
                }
            
            return {
                'method': 'prophet',
                'forecast': result,
                'total_forecasted': float(monthly_forecast['yhat'].sum())
            }
            
        except Exception as e:
            print(f"Prophet forecast error: {e}")
            return self._simple_forecast(df, months)
    
    def _simple_forecast(self, df: pd.DataFrame, months: int) -> Dict[str, Any]:
        """Simple forecasting using moving average"""
        if df.empty:
            return self._get_default_forecast(months)
        
        # Calculate average daily expense
        avg_daily = df['y'].mean()
        
        # Calculate trend (simple linear regression)
        if len(df) >= 2:
            x = np.arange(len(df))
            y = df['y'].values
            trend = np.polyfit(x, y, 1)[0] if len(x) > 1 else 0
        else:
            trend = 0
        
        # Generate forecast for next months
        result = {}
        total_forecasted = 0
        
        start_date = df['ds'].max()
        for i in range(months):
            month_date = start_date + timedelta(days=30 * (i + 1))
            month_str = month_date.strftime('%Y-%m')
            
            # Forecast = average + trend
            forecasted = avg_daily * 30 + (trend * len(df) * (i + 1))
            forecasted = max(0, forecasted)  # No negative
            
            result[month_str] = {
                'forecasted': float(forecasted),
                'lower': float(forecasted * 0.8),
                'upper': float(forecasted * 1.2)
            }
            
            total_forecasted += forecasted
        
        return {
            'method': 'simple_average',
            'forecast': result,
            'total_forecasted': float(total_forecasted)
        }
    
    def _get_default_forecast(self, months: int) -> Dict[str, Any]:
        """Default forecast when data is insufficient"""
        result = {}
        total = 0
        
        start_date = datetime.now()
        for i in range(months):
            month_date = start_date + timedelta(days=30 * (i + 1))
            month_str = month_date.strftime('%Y-%m')
            
            # Default: 5000 SAR per month
            forecasted = 5000.0
            result[month_str] = {
                'forecasted': forecasted,
                'lower': forecasted * 0.8,
                'upper': forecasted * 1.2
            }
            total += forecasted
        
        return {
            'method': 'default',
            'forecast': result,
            'total_forecasted': total
        }
    
    def forecast_by_category(self, expenses: List[Dict[str, Any]], months: int = 3) -> Dict[str, Dict[str, Any]]:
        """Forecast expenses by category"""
        if not expenses:
            return {}
        
        # Group by category
        categories = {}
        for exp in expenses:
            category = exp.get('category', 'Other')
            if category not in categories:
                categories[category] = []
            categories[category].append(exp)
        
        # Forecast each category
        result = {}
        for category, category_expenses in categories.items():
            result[category] = self.forecast_expenses(category_expenses, months)
        
        return result

