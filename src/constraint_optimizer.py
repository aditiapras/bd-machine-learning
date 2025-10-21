"""
Constraint Optimizer Module
Handles container constraints dan order optimization
"""

import pandas as pd
import numpy as np
from typing import Dict, List, Tuple
from dataclasses import dataclass


@dataclass
class ContainerConfig:
    """Container configuration untuk setiap maker"""
    maker: str
    container_20ft: int
    container_40ft: int
    can_combine: bool  # Bisa combine 20ft + 40ft
    
    def get_valid_quantities(self) -> List[int]:
        """Get valid order quantities untuk maker ini"""
        valid = []
        
        # Single containers
        if self.container_20ft > 0:
            valid.append(self.container_20ft)
        if self.container_40ft > 0:
            valid.append(self.container_40ft)
        
        # Combination (jika allowed)
        if self.can_combine and self.container_20ft > 0 and self.container_40ft > 0:
            valid.append(self.container_20ft + self.container_40ft)
        
        return sorted(valid)


class ConstraintOptimizer:
    """Optimizer untuk order dengan container constraints"""
    
    # Container configurations
    CONTAINER_CONFIGS = {
        'DA': ContainerConfig('DA', 20, 44, True),
        'XS': ContainerConfig('XS', 28, 56, True),
        'HN': ContainerConfig('HN', 28, 56, False)  # HN flexible, no strict rules
    }
    
    def __init__(self):
        self.configs = self.CONTAINER_CONFIGS
    
    def get_capacity_per_box(self, spec_data: pd.Series, maker: str) -> int:
        """Get capacity per box untuk spec dan maker tertentu"""
        capacity_col = f'Capa_{maker}'
        return int(spec_data[capacity_col]) if capacity_col in spec_data.index else 0
    
    def calculate_boxes_needed(self, quantity_ea: float, capacity_per_box: int) -> int:
        """
        Calculate jumlah box yang dibutuhkan
        MUST be full box (round up)
        """
        if capacity_per_box == 0:
            return 0
        
        boxes = np.ceil(quantity_ea / capacity_per_box)
        return int(boxes)
    
    def find_optimal_container_combination(self, boxes_needed: int, maker: str) -> Dict:
        """
        Find optimal container combination untuk jumlah box tertentu
        
        Returns:
            Dict dengan container combination dan total boxes
        """
        if maker not in self.configs:
            return {'error': f'Unknown maker: {maker}'}
        
        config = self.configs[maker]
        
        # HN: Flexible, no strict container rules
        if maker == 'HN':
            # Gunakan kombinasi container yang paling efisien
            container_40 = boxes_needed // config.container_40ft
            remaining = boxes_needed % config.container_40ft
            
            container_20 = 0
            if remaining > 0:
                if remaining <= config.container_20ft:
                    container_20 = 1
                else:
                    # Gunakan 40ft lagi
                    container_40 += 1
                    remaining = 0
            
            return {
                'maker': maker,
                'boxes_needed': boxes_needed,
                'container_20ft': container_20,
                'container_40ft': container_40,
                'total_boxes': container_20 * config.container_20ft + container_40 * config.container_40ft,
                'valid': True,
                'flexible': True
            }
        
        # DA & XS: Strict container rules
        valid_quantities = config.get_valid_quantities()
        
        # Find smallest valid quantity >= boxes_needed
        valid_qty = None
        for qty in valid_quantities:
            if qty >= boxes_needed:
                valid_qty = qty
                break
        
        # Jika tidak ada valid quantity yang cukup, gunakan multiple containers
        if valid_qty is None:
            # Use largest container multiple times
            largest = max(valid_quantities)
            multiplier = np.ceil(boxes_needed / largest)
            valid_qty = int(largest * multiplier)
        
        # Determine container combination
        container_20 = 0
        container_40 = 0
        
        if valid_qty == config.container_20ft:
            container_20 = 1
        elif valid_qty == config.container_40ft:
            container_40 = 1
        elif valid_qty == config.container_20ft + config.container_40ft:
            container_20 = 1
            container_40 = 1
        else:
            # Multiple containers
            if config.container_40ft > 0:
                container_40 = valid_qty // config.container_40ft
                remaining = valid_qty % config.container_40ft
                if remaining > 0:
                    container_20 = remaining // config.container_20ft
        
        return {
            'maker': maker,
            'boxes_needed': boxes_needed,
            'container_20ft': container_20,
            'container_40ft': container_40,
            'total_boxes': valid_qty,
            'valid': True,
            'flexible': False
        }
    
    def optimize_order(self, spec: str, quantity_ea: float, spec_data: pd.Series) -> Dict:
        """
        Optimize order untuk satu spec
        
        Args:
            spec: Spec bladder code
            quantity_ea: Quantity yang dibutuhkan (dalam EA)
            spec_data: Data row untuk spec ini (untuk get capacity info)
        
        Returns:
            Dict dengan order recommendation
        """
        # Get maker
        maker = spec_data['Maker']
        
        if pd.isna(maker) or maker not in self.configs:
            return {
                'spec': spec,
                'error': f'Invalid or unknown maker: {maker}',
                'valid': False
            }
        
        # Get capacity per box
        capacity = self.get_capacity_per_box(spec_data, maker)
        
        if capacity == 0:
            return {
                'spec': spec,
                'error': f'No capacity data for maker {maker}',
                'valid': False
            }
        
        # Calculate boxes needed
        boxes_needed = self.calculate_boxes_needed(quantity_ea, capacity)
        
        if boxes_needed == 0:
            return {
                'spec': spec,
                'maker': maker,
                'quantity_ea': 0,
                'boxes': 0,
                'container_20ft': 0,
                'container_40ft': 0,
                'valid': True,
                'no_order_needed': True
            }
        
        # Find optimal container combination
        container_plan = self.find_optimal_container_combination(boxes_needed, maker)
        
        # Calculate final quantities
        total_boxes = container_plan['total_boxes']
        total_ea = total_boxes * capacity
        
        return {
            'spec': spec,
            'maker': maker,
            'predicted_need_ea': quantity_ea,
            'capacity_per_box': capacity,
            'boxes_needed': boxes_needed,
            'container_20ft': container_plan['container_20ft'],
            'container_40ft': container_plan['container_40ft'],
            'total_boxes_ordered': total_boxes,
            'total_ea_ordered': total_ea,
            'excess_ea': total_ea - quantity_ea,
            'valid': True,
            'flexible': container_plan.get('flexible', False)
        }
    
    def optimize_multi_spec_order(self, predictions: Dict[str, float], 
                                  df: pd.DataFrame) -> pd.DataFrame:
        """
        Optimize orders untuk multiple specs
        Group by maker untuk container optimization
        
        Args:
            predictions: Dict {spec: predicted_quantity_ea}
            df: DataFrame dengan spec data
        
        Returns:
            DataFrame dengan order recommendations
        """
        orders = []
        
        for spec, quantity_ea in predictions.items():
            # Get spec data
            spec_data = df[df['Code'] == spec].iloc[-1]  # Get latest data
            
            # Optimize order
            order = self.optimize_order(spec, quantity_ea, spec_data)
            orders.append(order)
        
        # Convert to DataFrame
        orders_df = pd.DataFrame(orders)
        
        # Filter valid orders only
        orders_df = orders_df[orders_df['valid'] == True].copy()
        
        # Sort by maker and spec
        if len(orders_df) > 0:
            orders_df = orders_df.sort_values(['maker', 'spec'])
        
        return orders_df
    
    def group_by_container(self, orders_df: pd.DataFrame) -> Dict[str, List[Dict]]:
        """
        Group orders by container
        Satu container bisa berisi multiple specs dari maker yang sama
        
        Returns:
            Dict {maker: [container_groups]}
        """
        if len(orders_df) == 0:
            return {}
        
        grouped = {}
        
        for maker in orders_df['maker'].unique():
            maker_orders = orders_df[orders_df['maker'] == maker].copy()
            
            # Group by container type
            containers = []
            
            # Process each order
            for _, order in maker_orders.iterrows():
                container_info = {
                    'maker': maker,
                    'specs': [order['spec']],
                    'container_20ft': order['container_20ft'],
                    'container_40ft': order['container_40ft'],
                    'total_boxes': order['total_boxes_ordered'],
                    'total_ea': order['total_ea_ordered']
                }
                containers.append(container_info)
            
            grouped[maker] = containers
        
        return grouped
    
    def calculate_order_summary(self, orders_df: pd.DataFrame) -> Dict:
        """Calculate summary statistics untuk orders"""
        if len(orders_df) == 0:
            return {
                'total_specs': 0,
                'total_boxes': 0,
                'total_ea': 0,
                'total_containers_20ft': 0,
                'total_containers_40ft': 0,
                'makers': []
            }
        
        summary = {
            'total_specs': len(orders_df),
            'total_boxes': int(orders_df['total_boxes_ordered'].sum()),
            'total_ea': int(orders_df['total_ea_ordered'].sum()),
            'total_containers_20ft': int(orders_df['container_20ft'].sum()),
            'total_containers_40ft': int(orders_df['container_40ft'].sum()),
            'makers': orders_df['maker'].unique().tolist()
        }
        
        # Summary by maker
        maker_summary = orders_df.groupby('maker').agg({
            'spec': 'count',
            'total_boxes_ordered': 'sum',
            'total_ea_ordered': 'sum',
            'container_20ft': 'sum',
            'container_40ft': 'sum'
        }).to_dict('index')
        
        summary['by_maker'] = maker_summary
        
        return summary


if __name__ == "__main__":
    # Test constraint optimizer
    optimizer = ConstraintOptimizer()
    
    # Test DA
    print("=== Test DA ===")
    result = optimizer.find_optimal_container_combination(30, 'DA')
    print(result)
    
    # Test XS
    print("\n=== Test XS ===")
    result = optimizer.find_optimal_container_combination(50, 'XS')
    print(result)
    
    # Test HN
    print("\n=== Test HN ===")
    result = optimizer.find_optimal_container_combination(35, 'HN')
    print(result)
