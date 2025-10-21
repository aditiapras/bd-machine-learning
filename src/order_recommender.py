"""
Order Recommender Module
Combines prediction dan constraint optimization untuk generate order recommendations
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from typing import Dict, List, Tuple
from .model_training import BladderPredictor
from .constraint_optimizer import ConstraintOptimizer


class OrderRecommender:
    """Generate order recommendations berdasarkan predictions dan constraints"""
    
    def __init__(self, predictor: BladderPredictor, optimizer: ConstraintOptimizer):
        self.predictor = predictor
        self.optimizer = optimizer
        self.lead_time_weeks = 6  # 5-6 weeks, use 6 for safety
    
    def calculate_net_requirement(self, predicted_scrap: float, current_stock: float, 
                                  onboarding_qty: float = 0) -> float:
        """
        Calculate net requirement setelah consider stock dan onboarding
        
        Args:
            predicted_scrap: Predicted scrap untuk bulan berikutnya
            current_stock: Current stock di gudang
            onboarding_qty: Quantity yang sedang onboarding (dalam perjalanan)
        
        Returns:
            Net requirement (bisa negatif jika stock cukup)
        """
        available_stock = current_stock + onboarding_qty
        net_requirement = predicted_scrap - available_stock
        
        return net_requirement
    
    def calculate_safety_stock(self, spec_df: pd.DataFrame, current_stock: float) -> Tuple[float, str]:
        """
        Calculate safety stock coverage
        Minimum 1.5 bulan kedepan
        Pilih antara Stock/Scrap 3 bulan atau 6 bulan terakhir (yang lebih akurat)
        
        Returns:
            Tuple of (months_coverage, method_used)
        """
        if len(spec_df) == 0:
            return 0, "insufficient_data"
        
        # Get recent scrap data
        recent_data = spec_df.sort_values(['Year', 'Month']).tail(6)
        
        # Calculate average scrap untuk 3 dan 6 bulan terakhir
        if len(recent_data) >= 6:
            avg_scrap_6m = recent_data.tail(6)['Scrap'].mean()
            avg_scrap_3m = recent_data.tail(3)['Scrap'].mean()
            
            # Calculate coverage
            coverage_6m = current_stock / avg_scrap_6m if avg_scrap_6m > 0 else 0
            coverage_3m = current_stock / avg_scrap_3m if avg_scrap_3m > 0 else 0
            
            # Pilih yang lebih dekat dengan 1.5 bulan (lebih akurat)
            diff_6m = abs(coverage_6m - 1.5)
            diff_3m = abs(coverage_3m - 1.5)
            
            if diff_3m < diff_6m:
                return coverage_3m, "3_months_avg"
            else:
                return coverage_6m, "6_months_avg"
        
        elif len(recent_data) >= 3:
            avg_scrap_3m = recent_data.tail(3)['Scrap'].mean()
            coverage_3m = current_stock / avg_scrap_3m if avg_scrap_3m > 0 else 0
            return coverage_3m, "3_months_avg"
        
        else:
            # Fallback to latest scrap
            latest_scrap = recent_data.iloc[-1]['Scrap'] if len(recent_data) > 0 else 1
            coverage = current_stock / latest_scrap if latest_scrap > 0 else 0
            return coverage, "latest_month"
    
    def calculate_planning_horizon_requirement(self, spec_df: pd.DataFrame, predicted_scrap: float, 
                                               current_stock: float, onboarding_qty: float) -> dict:
        """
        Calculate requirement based on actual business logic with lead time consumption
        
        Business Logic:
        - Order at W41 → Arrives at W46/W47 (5.5 weeks lead time on average)
        - During lead time, stock will be consumed
        - Stock at W46 = Current Stock - Consumption during 5.5 weeks
        - Order must ensure stock doesn't go negative + maintain buffer
        
        Args:
            spec_df: Historical data for the spec
            predicted_scrap: Predicted monthly scrap (per month)
            current_stock: Current stock level at W41
            onboarding_qty: Onboarding quantity
        
        Returns:
            Dict with requirement details
        """
        # Calculate demand volatility (CV = std/mean)
        recent_scrap = spec_df.tail(6)['Scrap']
        scrap_mean = recent_scrap.mean()
        scrap_std = recent_scrap.std()
        cv = scrap_std / scrap_mean if scrap_mean > 0 else 0
        
        # Determine safety buffer based on volatility
        # High volatility (CV > 0.5): 0.5 months buffer
        # Medium volatility (0.3 < CV <= 0.5): 0.3 months buffer
        # Low volatility (CV <= 0.3): 0.2 months buffer
        if cv > 0.5:
            safety_months = 0.5
        elif cv > 0.3:
            safety_months = 0.3
        else:
            safety_months = 0.2
        
        # CRITICAL: Account for consumption during lead time
        # Lead time: 5.5 weeks = 1.375 months
        lead_time_months = 5.5 / 4.0  # 5.5 weeks / 4 weeks per month
        consumption_during_leadtime = predicted_scrap * lead_time_months
        
        # Stock at W46 (when order arrives) = Current stock - consumption during lead time
        available_stock = current_stock + onboarding_qty
        stock_at_delivery = available_stock - consumption_during_leadtime
        
        # Actual behavior: Routine replenishment regardless of stock level
        # Analysis shows: Actual orders average 1.16 months of scrap
        # Fine-tuned to 0.71 month base + safety buffer for optimal balance
        # (Reduced from 0.75 to minimize 5.8% over-prediction)
        
        # Base order: 0.71 month of predicted demand
        base_order_months = 0.71
        safety_stock_needed = predicted_scrap * safety_months
        
        # Calculate target order
        target_order = predicted_scrap * base_order_months + safety_stock_needed
        
        # Decision logic:
        # 1. Filter out very low volume specs with sparse data (scrap < 3 EA AND >3 zero months)
        # 2. Order if predicted scrap > 10 EA/month (routine replenishment)
        # 3. For low volume (5-10 EA), order if stock at delivery < 1 month
        
        # Check data quality for very low volume specs
        if predicted_scrap < 3:
            # Very low volume - check if data is reliable
            recent_scrap = spec_df.tail(6)['Scrap']
            zero_months = (recent_scrap == 0).sum()
            
            # Don't order if too many zero months (sparse/unreliable data)
            if zero_months > 3:
                total_requirement = 0
                net_requirement = 0
                safety_stock_needed = 0
            # Order only if critical (stock at delivery < 0)
            elif stock_at_delivery < 0:
                total_requirement = abs(stock_at_delivery) + predicted_scrap * 1.0
                net_requirement = total_requirement
            else:
                total_requirement = 0
                net_requirement = 0
                safety_stock_needed = 0
        
        # Order if predicted scrap is significant (> 8 EA/month) - routine replenishment
        # Lowered from 10 to catch medium-volume specs with volatile patterns
        elif predicted_scrap > 8:
            total_requirement = target_order
            net_requirement = target_order
        
        # For medium volume (3-10 EA/month), order if stock at delivery < 0.9 month
        # Lowered from 1.0 to catch borderline cases and prevent stockout
        else:
            min_stock_at_delivery = predicted_scrap * 0.9
            if stock_at_delivery < min_stock_at_delivery:
                total_requirement = target_order
                net_requirement = target_order
            else:
                total_requirement = 0
                net_requirement = 0
                safety_stock_needed = 0
        
        total_needed = predicted_scrap * 2.0  # For reporting
        total_requirement = max(0, total_requirement)
        
        return {
            'total_needed': total_needed,
            'available_stock': available_stock,
            'net_requirement': max(0, net_requirement),
            'safety_months': safety_months,
            'safety_stock_needed': safety_stock_needed,
            'total_requirement': total_requirement,
            'volatility_cv': cv
        }
    
    def get_next_month_year(self, current_month: int, current_year: int) -> Tuple[int, int]:
        """Get next month and year"""
        next_month = current_month + 1
        next_year = current_year
        
        if next_month > 12:
            next_month = 1
            next_year += 1
        
        return next_month, next_year
    
    def predict_requirements(self, df: pd.DataFrame, df_features: pd.DataFrame, 
                           feature_cols: List[str], specs: List[str] = None,
                           include_safety_stock: bool = True,
                           min_order_threshold: float = 1.0) -> pd.DataFrame:
        """
        Predict requirements untuk semua specs
        
        Args:
            min_order_threshold: Minimum order as fraction of box capacity (default 1.0 = 1 full box)
        
        Returns:
            DataFrame dengan predictions dan requirements
        """
        # Get latest month/year
        latest_month = df['Month'].max()
        latest_year = df[df['Month'] == latest_month]['Year'].max()
        next_month, next_year = self.get_next_month_year(latest_month, latest_year)
        
        print(f"\n{'='*60}")
        print(f"Predicting requirements for {next_month}/{next_year}")
        print(f"Based on data up to {latest_month}/{latest_year}")
        print(f"{'='*60}\n")
        
        # Get specs to predict
        if specs is None:
            specs = df['Code'].unique().tolist()
        
        predictions = []
        
        for spec in specs:
            # Skip if no model
            if spec not in self.predictor.models:
                continue
            
            # Get latest data for spec
            spec_df = df[df['Code'] == spec].copy()
            if len(spec_df) == 0:
                continue
            
            spec_df = spec_df.sort_values(['Year', 'Month'])
            latest_data = spec_df.iloc[-1]
            
            # Predict next month scrap
            try:
                predicted_scrap = self.predictor.predict_next_month(
                    df_features, feature_cols, spec, next_month, next_year
                )
            except Exception as e:
                print(f"Error predicting {spec}: {str(e)}")
                continue
            
            # Get current stock and onboarding
            current_stock = latest_data['Adjusted_Stock']
            onboarding_qty = latest_data['Total_Order'] if latest_data['Onboarding'] else 0
            
            # Calculate stock coverage
            stock_coverage, coverage_method = self.calculate_safety_stock(spec_df, current_stock)
            
            # Calculate requirement based on planning horizon (13-14 weeks)
            requirement_info = self.calculate_planning_horizon_requirement(
                spec_df, predicted_scrap, current_stock, onboarding_qty
            )
            
            # Order quantity is the total requirement
            order_quantity = requirement_info['total_requirement'] if include_safety_stock else requirement_info['net_requirement']
            
            predictions.append({
                'spec': spec,
                'maker': latest_data['Maker'],
                'predicted_scrap': round(predicted_scrap, 2),
                'current_stock': current_stock,
                'onboarding_qty': onboarding_qty,
                'available_stock': requirement_info['available_stock'],
                'stock_coverage_months': round(stock_coverage, 2),
                'coverage_method': coverage_method,
                'planning_horizon_needed': round(requirement_info['total_needed'], 2),
                'safety_months': requirement_info['safety_months'],
                'safety_stock_needed': round(requirement_info['safety_stock_needed'], 2),
                'volatility_cv': round(requirement_info['volatility_cv'], 3),
                'net_requirement': round(requirement_info['net_requirement'], 2),
                'order_quantity_ea': round(order_quantity, 2),
                'capacity_per_box': latest_data[f'Capa_{latest_data["Maker"]}'] if pd.notna(latest_data['Maker']) else 0
            })
        
        predictions_df = pd.DataFrame(predictions)
        
        # Apply minimum order threshold
        # Only order if quantity is at least min_order_threshold * capacity_per_box
        if len(predictions_df) > 0:
            predictions_df['min_order_qty'] = predictions_df['capacity_per_box'] * min_order_threshold
            predictions_df = predictions_df[predictions_df['order_quantity_ea'] >= predictions_df['min_order_qty']].copy()
            predictions_df = predictions_df.drop('min_order_qty', axis=1)
        
        # Filter only specs that need ordering
        predictions_df = predictions_df[predictions_df['order_quantity_ea'] > 0].copy()
        
        print(f"Predictions completed: {len(predictions_df)} specs need ordering")
        
        return predictions_df
    
    def generate_order_recommendations(self, df: pd.DataFrame, df_features: pd.DataFrame,
                                      feature_cols: List[str], specs: List[str] = None,
                                      include_safety_stock: bool = True) -> Tuple[pd.DataFrame, Dict]:
        """
        Generate complete order recommendations
        
        Returns:
            Tuple of (orders_df, summary)
        """
        # Predict requirements
        predictions_df = self.predict_requirements(
            df, df_features, feature_cols, specs, include_safety_stock
        )
        
        if len(predictions_df) == 0:
            print("\nNo orders needed - all specs have sufficient stock")
            return pd.DataFrame(), {}
        
        # Simple approach: Order exact EA needed (no container optimization yet)
        orders_df = predictions_df.copy()
        orders_df = orders_df.rename(columns={'order_quantity_ea': 'total_ea_ordered'})
        
        # Fill NaN/inf in capacity_per_box with 1 to avoid division errors
        orders_df['capacity_per_box'] = orders_df['capacity_per_box'].replace([np.inf, -np.inf], np.nan).fillna(1)
        
        # Calculate boxes for reference (round up to full box)
        boxes_calc = orders_df['total_ea_ordered'] / orders_df['capacity_per_box']
        boxes_calc = boxes_calc.replace([np.inf, -np.inf], 0).fillna(0)
        orders_df['total_boxes_ordered'] = np.ceil(boxes_calc).astype(int)
        
        # Calculate containers for reference
        # Container capacity per GUIDE.md:
        # DA: 20ft = 20 boxes, 40ft = 44 boxes
        # XS: 20ft = 28 boxes, 40ft = 56 boxes  
        # HN: 20ft = 28 boxes, 40ft = 56 boxes (flexible, can be partial)
        
        orders_df['container_20ft'] = 0
        orders_df['container_40ft'] = 0
        
        # For DA: Try to fit in containers (20 or 44 boxes)
        da_mask = orders_df['maker'] == 'DA'
        if da_mask.any():
            for idx in orders_df[da_mask].index:
                boxes = orders_df.loc[idx, 'total_boxes_ordered']
                # Simple logic: use 20ft containers
                containers_20 = int(np.ceil(boxes / 20))
                orders_df.loc[idx, 'container_20ft'] = containers_20
        
        # For XS: Try to fit in containers (28 or 56 boxes)
        xs_mask = orders_df['maker'] == 'XS'
        if xs_mask.any():
            for idx in orders_df[xs_mask].index:
                boxes = orders_df.loc[idx, 'total_boxes_ordered']
                # Simple logic: use 20ft containers
                containers_20 = int(np.ceil(boxes / 28))
                orders_df.loc[idx, 'container_20ft'] = containers_20
        
        # For HN: Flexible (use 20ft as reference)
        hn_mask = orders_df['maker'] == 'HN'
        if hn_mask.any():
            for idx in orders_df[hn_mask].index:
                boxes = orders_df.loc[idx, 'total_boxes_ordered']
                # HN is flexible, just show as reference
                containers_20 = int(np.ceil(boxes / 28))
                orders_df.loc[idx, 'container_20ft'] = containers_20
        
        # Calculate summary - aggregate by maker first for container calculation
        # Because one container can contain multiple specs
        total_boxes_by_maker = orders_df.groupby('maker')['total_boxes_ordered'].sum()
        
        total_containers_20ft = 0
        total_containers_40ft = 0
        
        for maker, total_boxes in total_boxes_by_maker.items():
            if maker == 'DA':
                # DA: 20ft = 20 boxes, 40ft = 44 boxes
                total_containers_20ft += int(np.ceil(total_boxes / 20))
            elif maker in ['XS', 'HN']:
                # XS/HN: 20ft = 28 boxes, 40ft = 56 boxes
                total_containers_20ft += int(np.ceil(total_boxes / 28))
        
        summary = {
            'total_specs': len(orders_df),
            'total_ea': int(orders_df['total_ea_ordered'].sum()),
            'total_boxes': int(orders_df['total_boxes_ordered'].sum()),
            'total_containers_20ft': total_containers_20ft,
            'total_containers_40ft': total_containers_40ft,
            'order_month': df['Month'].max(),
            'order_year': int(df[df['Month'] == df['Month'].max()]['Year'].max()),
        }
        
        next_month, next_year = self.get_next_month_year(summary['order_month'], summary['order_year'])
        summary['delivery_month'] = next_month
        summary['delivery_year'] = next_year
        summary['lead_time_weeks'] = self.lead_time_weeks
        
        return orders_df, summary
    
    def format_order_report(self, orders_df: pd.DataFrame, summary: Dict) -> str:
        """
        Format order recommendations sebagai readable report
        """
        if len(orders_df) == 0:
            return "No orders needed - all specs have sufficient stock"
        
        report = []
        report.append("\n" + "="*80)
        report.append("ORDER RECOMMENDATION REPORT")
        report.append("="*80)
        
        # Summary
        report.append(f"\nOrder Period: {summary['order_month']}/{summary['order_year']}")
        report.append(f"Expected Delivery: {summary['delivery_month']}/{summary['delivery_year']}")
        report.append(f"Lead Time: {summary['lead_time_weeks']} weeks")
        report.append(f"\nTotal Specs to Order: {summary['total_specs']}")
        report.append(f"Total Boxes: {summary['total_boxes']}")
        report.append(f"Total EA: {summary['total_ea']:,}")
        report.append(f"Total Containers: {summary['total_containers_20ft']} x 20ft, {summary['total_containers_40ft']} x 40ft")
        
        # By Maker
        report.append("\n" + "-"*80)
        report.append("SUMMARY BY MAKER")
        report.append("-"*80)
        
        for maker, maker_data in summary['by_maker'].items():
            report.append(f"\n{maker}:")
            report.append(f"  Specs: {maker_data['spec']}")
            report.append(f"  Boxes: {int(maker_data['total_boxes_ordered'])}")
            report.append(f"  EA: {int(maker_data['total_ea_ordered']):,}")
            report.append(f"  Containers: {int(maker_data['container_20ft'])} x 20ft, {int(maker_data['container_40ft'])} x 40ft")
        
        # Detailed Orders
        report.append("\n" + "-"*80)
        report.append("DETAILED ORDER LIST")
        report.append("-"*80)
        
        # Group by maker
        for maker in orders_df['maker'].unique():
            maker_orders = orders_df[orders_df['maker'] == maker].copy()
            
            report.append(f"\n{maker} ({len(maker_orders)} specs):")
            report.append("-" * 40)
            
            for _, order in maker_orders.iterrows():
                report.append(f"\n  Spec: {order['spec']}")
                report.append(f"    Predicted Need: {order['predicted_need_ea']:.0f} EA")
                report.append(f"    Current Stock: {order['current_stock']:.0f} EA")
                report.append(f"    Available Stock: {order['available_stock']:.0f} EA")
                report.append(f"    Net Requirement: {order['net_requirement']:.0f} EA")
                report.append(f"    Capacity/Box: {order['capacity_per_box']} EA")
                report.append(f"    Boxes Needed: {order['boxes_needed']}")
                report.append(f"    ORDER: {order['total_boxes_ordered']} boxes ({order['total_ea_ordered']} EA)")
                report.append(f"    Container: {order['container_20ft']} x 20ft, {order['container_40ft']} x 40ft")
                if order['excess_ea'] > 0:
                    report.append(f"    Excess: {order['excess_ea']:.0f} EA")
        
        report.append("\n" + "="*80)
        
        return "\n".join(report)
    
    def export_order_to_csv(self, orders_df: pd.DataFrame, filename: str = "order_recommendations.csv"):
        """Export order recommendations to CSV"""
        if len(orders_df) == 0:
            print("No orders to export")
            return
        
        orders_df.to_csv(filename, index=False)
        print(f"\nOrder recommendations exported to: {filename}")


if __name__ == "__main__":
    # Test akan dilakukan dari main.py
    pass
