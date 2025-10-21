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
    
    def calculate_safety_stock_requirement(self, predicted_scrap: float, stock_coverage: float, 
                                          min_coverage_months: float = 1.5) -> float:
        """
        Calculate additional stock needed untuk mencapai minimum coverage
        
        Args:
            predicted_scrap: Predicted scrap per month
            stock_coverage: Current stock coverage in months
            min_coverage_months: Minimum required coverage (default 1.5 months)
        
        Returns:
            Additional stock needed
        """
        if stock_coverage >= min_coverage_months:
            return 0  # Stock sudah cukup
        
        # Calculate additional stock needed
        required_stock = predicted_scrap * min_coverage_months
        additional_needed = required_stock * (min_coverage_months - stock_coverage)
        
        return max(0, additional_needed)
    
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
                           include_safety_stock: bool = True) -> pd.DataFrame:
        """
        Predict requirements untuk semua specs
        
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
            
            # Calculate net requirement
            net_requirement = self.calculate_net_requirement(
                predicted_scrap, current_stock, onboarding_qty
            )
            
            # Add safety stock requirement if needed (minimum 1.5 months coverage)
            safety_stock_needed = 0
            if include_safety_stock:
                safety_stock_needed = self.calculate_safety_stock_requirement(
                    predicted_scrap, stock_coverage, min_coverage_months=1.5
                )
                net_requirement += safety_stock_needed
            
            # Only order if net requirement > 0
            order_quantity = max(0, net_requirement)
            
            predictions.append({
                'spec': spec,
                'maker': latest_data['Maker'],
                'predicted_scrap': round(predicted_scrap, 2),
                'current_stock': current_stock,
                'onboarding_qty': onboarding_qty,
                'available_stock': current_stock + onboarding_qty,
                'stock_coverage_months': round(stock_coverage, 2),
                'coverage_method': coverage_method,
                'safety_stock_needed': round(safety_stock_needed, 2),
                'net_requirement': round(net_requirement, 2),
                'order_quantity_ea': round(order_quantity, 2),
                'capacity_per_box': latest_data[f'Capa_{latest_data["Maker"]}'] if pd.notna(latest_data['Maker']) else 0
            })
        
        predictions_df = pd.DataFrame(predictions)
        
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
        
        # Create predictions dict for optimizer
        predictions_dict = dict(zip(predictions_df['spec'], predictions_df['order_quantity_ea']))
        
        # Optimize orders with constraints
        orders_df = self.optimizer.optimize_multi_spec_order(predictions_dict, df)
        
        # Merge with predictions untuk full info
        if len(orders_df) > 0:
            orders_df = orders_df.merge(
                predictions_df[['spec', 'predicted_scrap', 'current_stock', 'available_stock', 'net_requirement']],
                on='spec',
                how='left'
            )
        
        # Calculate summary
        summary = self.optimizer.calculate_order_summary(orders_df)
        
        # Add lead time info
        summary['order_month'] = df['Month'].max()
        summary['order_year'] = df[df['Month'] == summary['order_month']]['Year'].max()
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
